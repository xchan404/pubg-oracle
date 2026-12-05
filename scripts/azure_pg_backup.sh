#!/usr/bin/env bash
# scripts/azure_pg_backup.sh - PostgreSQL dump -> Azure Blob Storage.
# Run ON the Azure VM. Uses the VM's managed identity (az login --identity),
# so no storage key is read, printed or stored.
#
# Inputs (env or .env):
#   STG              required, storage account name
#   CONTAINER        optional, default backups
#   POSTGRES_USER    required
#   POSTGRES_DB      required
#   BACKUP_DIR       optional, default /data/backups
#   COMPOSE_FILES    optional, default "-f docker-compose.yml -f compose.azure.yaml"
set -euo pipefail

cd "$(dirname "$0")/.."

if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source <(grep -E '^(STG|CONTAINER|POSTGRES_USER|POSTGRES_DB)=' .env)
  set +a
fi

: "${STG:?STG is not set}"
: "${POSTGRES_USER:?POSTGRES_USER is not set}"
: "${POSTGRES_DB:?POSTGRES_DB is not set}"
CONTAINER="${CONTAINER:-backups}"
BACKUP_DIR="${BACKUP_DIR:-/data/backups}"
COMPOSE_FILES="${COMPOSE_FILES:--f docker-compose.yml -f compose.azure.yaml}"

mkdir -p "$BACKUP_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
FILE="$BACKUP_DIR/pubg_oracle_${STAMP}.dump"
PART="$FILE.part"
trap 'rm -f "$PART"' EXIT

# shellcheck disable=SC2086
sudo docker compose $COMPOSE_FILES exec -T db \
  pg_dump --format=custom --compress=6 --no-owner \
  -U "$POSTGRES_USER" -d "$POSTGRES_DB" > "$PART"

if [[ "$(head -c 5 "$PART")" != "PGDMP" ]]; then
  echo "dump file is not a valid pg_dump archive: $PART" >&2
  exit 1
fi
mv "$PART" "$FILE"
echo "dump: $FILE ($(du -h "$FILE" | cut -f1))"

KEY="backups/postgres/$(basename "$FILE")"
az storage blob upload --account-name "$STG" -c "$CONTAINER" \
  -n "$KEY" -f "$FILE" --auth-mode login --overwrite --only-show-errors

az storage blob show --account-name "$STG" -c "$CONTAINER" -n "$KEY" \
  --auth-mode login --query '{name:name,size:properties.contentLength,sha256:properties.contentSettings.contentMd5}' \
  --output table

ls -1t "$BACKUP_DIR"/pubg_oracle_*.dump 2>/dev/null | tail -n +8 | xargs -r rm -f
echo "backup OK"

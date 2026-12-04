#!/usr/bin/env bash
# scripts/backup_pg.sh — PostgreSQL backup to S3 (run on the EC2 host).
#
# What it does:
#   1. pg_dump --format=custom inside the running `db` container (compressed).
#   2. Writes the dump to $BACKUP_DIR on the EBS volume.
#   3. Uploads it to s3://$S3_BUCKET/backups/postgres/ using the EC2 instance
#      profile (LabRole). No access keys are used or stored.
#   4. Prints the S3 object and its version id (bucket versioning is ON).
#
# Inputs (env or .env in the repo root):
#   S3_BUCKET          required, e.g. pubg-oracle-cse363-<account-id>
#   POSTGRES_USER      required (same as the db service)
#   POSTGRES_DB        required
#   BACKUP_DIR         optional, default /mnt/pubg-data/backups
#   COMPOSE_FILES      optional, default "-f docker-compose.yml -f compose.aws.yaml"
#
# Expected output: dump size, "upload: ... to s3://...", and a version id.
# Exit code is non-zero on any failure (set -euo pipefail).
set -euo pipefail

cd "$(dirname "$0")/.."

# Load only the variables we need from .env without echoing anything.
if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source <(grep -E '^(S3_BUCKET|POSTGRES_USER|POSTGRES_DB|AWS_REGION)=' .env)
  set +a
fi

: "${S3_BUCKET:?S3_BUCKET is not set}"
: "${POSTGRES_USER:?POSTGRES_USER is not set}"
: "${POSTGRES_DB:?POSTGRES_DB is not set}"
BACKUP_DIR="${BACKUP_DIR:-/mnt/pubg-data/backups}"
COMPOSE_FILES="${COMPOSE_FILES:--f docker-compose.yml -f compose.aws.yaml}"
REGION="${AWS_REGION:-us-east-1}"

command -v aws >/dev/null || { echo "aws CLI not found" >&2; exit 1; }
mkdir -p "$BACKUP_DIR"

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
FILE="$BACKUP_DIR/pubg_oracle_${STAMP}.dump"
PART="$FILE.part"
# A failed dump must not stay behind and push good dumps out of the rotation.
trap 'rm -f "$PART"' EXIT

# shellcheck disable=SC2086
docker compose $COMPOSE_FILES exec -T db \
  pg_dump --format=custom --compress=6 --no-owner \
  -U "$POSTGRES_USER" -d "$POSTGRES_DB" > "$PART"

# A custom-format dump starts with the magic bytes "PGDMP".
if [[ "$(head -c 5 "$PART")" != "PGDMP" ]]; then
  echo "dump file is not a valid pg_dump archive: $PART" >&2
  exit 1
fi
mv "$PART" "$FILE"
echo "dump: $FILE ($(du -h "$FILE" | cut -f1))"

KEY="backups/postgres/$(basename "$FILE")"
aws s3 cp "$FILE" "s3://$S3_BUCKET/$KEY" --region "$REGION" --only-show-errors
aws s3api head-object --bucket "$S3_BUCKET" --key "$KEY" --region "$REGION" \
  --query '{Key:`'"$KEY"'`,Size:ContentLength,VersionId:VersionId}' --output table

# Keep the newest 7 local dumps; S3 keeps all versions.
ls -1t "$BACKUP_DIR"/pubg_oracle_*.dump 2>/dev/null | tail -n +8 | xargs -r rm -f
echo "backup OK"

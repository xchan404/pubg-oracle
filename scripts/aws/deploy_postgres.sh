#!/usr/bin/env bash
# scripts/aws/deploy_postgres.sh — one-time host preparation for the `db`
# (PostgreSQL) service on the EC2 instance. Run from the repo root on EC2.
#
# What it does (idempotent; safe to run again):
#   1. Checks that /mnt/pubg-data is a mounted EBS volume (not the root disk).
#   2. Creates /mnt/pubg-data/postgres owned by uid/gid 999 (the postgres
#      user in the official image) with mode 700, and /mnt/pubg-data/backups.
#   3. Adds POSTGRES_USER / POSTGRES_DB / POSTGRES_PASSWORD to .env if they
#      are missing. The password is generated here (openssl rand -hex 24),
#      written only to .env and never printed. .env is set to mode 600.
#   4. Adds S3_BUCKET to .env if missing (the bucket whose name starts with
#      pubg-oracle-cse363-), for scripts/backup_pg.sh.
#
# Expected output: the data dir ownership line and "prepare OK".
set -euo pipefail
cd "$(dirname "$0")/../.."

DATA_ROOT="${DATA_ROOT:-/mnt/pubg-data}"
PGDIR="$DATA_ROOT/postgres"

if ! mountpoint -q "$DATA_ROOT"; then
  echo "$DATA_ROOT is not a mount point: refusing to put the database on the root disk" >&2
  exit 1
fi

sudo mkdir -p "$PGDIR" "$DATA_ROOT/backups"
sudo chown 999:999 "$PGDIR"
sudo chmod 700 "$PGDIR"
sudo chown "$(id -u):$(id -g)" "$DATA_ROOT/backups"
stat -c '%n owner=%u:%g mode=%a' "$PGDIR"

touch .env
chmod 600 .env
add_if_missing() {  # name value (value is never echoed)
  grep -q "^$1=" .env || printf '%s=%s\n' "$1" "$2" >> .env
}
add_if_missing POSTGRES_USER pubg
add_if_missing POSTGRES_DB pubg_oracle
if ! grep -q '^POSTGRES_PASSWORD=.\+' .env || grep -qi '^POSTGRES_PASSWORD=change_me' .env; then
  sed -i '/^POSTGRES_PASSWORD=/d' .env
  printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 24)" >> .env
fi
if ! grep -q '^S3_BUCKET=.\+' .env; then
  bucket="$(aws s3 ls | awk '/pubg-oracle-cse363-/{print $3; exit}')"
  if [[ -n "$bucket" ]]; then
    sed -i '/^S3_BUCKET=/d' .env
    printf 'S3_BUCKET=%s\n' "$bucket" >> .env
  fi
fi
echo ".env keys: $(grep -oE '^(POSTGRES_[A-Z]+|S3_BUCKET|DATABASE_URL)=' .env | tr '\n' ' ')"
echo "prepare OK"

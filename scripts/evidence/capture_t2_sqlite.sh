#!/usr/bin/env bash
# T2 logs + memory + re-check of the pre-migration SQLite backup. Read-only. Run from the repo root on EC2.
C="docker compose -f docker-compose.yml -f compose.aws.yaml"
B=/mnt/pubg-data/backups/pubg_accounts_pre_pg_20261204T122814Z.db
LIVE=/mnt/pubg-data/data/raw/sqlite/pubg_accounts.db
BK=$(grep '^S3_BUCKET=' .env | cut -d= -f2)
echo "### date"; date -u
echo "### deployed commit"; git log --oneline -1
echo "### docker compose ps"; $C ps --format "table {{.Name}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}" </dev/null
echo "### docker compose logs --tail 15 db"; $C logs --no-color --tail 15 db </dev/null
echo "### docker compose logs --tail 15 api"; $C logs --no-color --tail 15 api </dev/null
echo "### healthcheck state"; for c in db api mcp scheduler; do docker inspect -f "{{.Name}} {{.State.Health.Status}}" "pubg-oracle-$c-1"; done
echo "### free -m"; free -m
echo "### swapon --show"; swapon --show
echo "### SQLite: sha256 of the live file (12:28 UTC value was ad098e32...821ef) and of the backup"
sha256sum "$LIVE" "$B"
echo "### SQLite backup: integrity_check"; sqlite3 "$B" "PRAGMA integrity_check"
echo "### SQLite backup: row counts"
for t in $(sqlite3 "$B" "select name from sqlite_master where type='table' order by name"); do
  echo "$t $(sqlite3 "$B" "select count(*) from \"$t\"")"
done
echo "### S3 object of the backup (head-object)"
aws s3api head-object --bucket "$BK" --key "backups/sqlite/$(basename "$B")" \
  --query '{Size:ContentLength,VersionId:VersionId,SSE:ServerSideEncryption}' --output table

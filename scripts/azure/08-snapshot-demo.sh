#!/usr/bin/env bash
# 08-snapshot-demo.sh - prove managed-disk + snapshot recovery.
#
# Runs locally (needs az CLI logged in + SSH key). Steps:
#   1. write a marker row in Postgres and a marker file on /data
#   2. stop the db container, snapshot disk-pubg-data (crash-free copy), start db
#   3. simulate data loss: drop the marker table and delete the marker file
#   4. create disk-pubg-restore from the snapshot, attach LUN 1, mount /restore
#   5. verify the marker file and marker row are back on the restored disk
#
# Usage: LOC=spaincentral bash scripts/azure/08-snapshot-demo.sh
set -euo pipefail

# Git Bash on Windows rewrites /subscriptions/... arguments into C:/... paths.
export MSYS_NO_PATHCONV=1

RG="${RG:-rg-pubg-oracle-azure}"
VM="${VM:-vm-pubg-oracle}"
KEY="${KEY:-$HOME/.ssh/pubg-oracle-azure}"
DISK="${DISK:-disk-pubg-data}"
DISK2="${DISK2:-disk-pubg-restore}"
PIP="${PIP:-pip-pubg-oracle}"
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
SNAP="${SNAP:-snap-pubg-data-$STAMP}"
COMPOSE="sudo docker compose -f docker-compose.yml -f compose.azure.yaml"
REMOTE="cd ~/pubg-oracle && $COMPOSE"

IP=$(az network public-ip show -g "$RG" -n "$PIP" --query ipAddress -o tsv)
SSH=(ssh -i "$KEY" -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15 "azureuser@$IP")

remote() { "${SSH[@]}" "$@"; }

echo "== ensure db is running =="
remote "cd ~/pubg-oracle && $COMPOSE start db"
sleep 5

echo "== 1. write marker (row + file) on the managed disk =="
remote 'bash -s' <<EOF
set -euo pipefail
$REMOTE exec -T db psql -U pubg -d pubg_oracle -v ON_ERROR_STOP=1 <<'SQL'
CREATE TABLE IF NOT EXISTS azure_disk_marker (
  id int primary key,
  note text not null,
  created_utc timestamptz not null default now()
);
INSERT INTO azure_disk_marker (id, note)
VALUES (1, 'before snapshot $STAMP')
ON CONFLICT (id) DO UPDATE SET note = EXCLUDED.note, created_utc = now();
SELECT * FROM azure_disk_marker;
SQL
echo "marker-note before-snapshot-$STAMP" | sudo tee /data/backups/marker.txt
sha256sum /data/backups/marker.txt
EOF

echo
echo "== 2. stop db for a consistent snapshot, snapshot, start db =="
remote "cd ~/pubg-oracle && $COMPOSE stop db"
disk_id=$(az disk show -g "$RG" -n "$DISK" --query id -o tsv)
echo "source disk: $disk_id"
az snapshot create -g "$RG" -n "$SNAP" --source "$disk_id" --sku Standard_LRS \
  --tags project=cse363-bonus owner=student --output table
az snapshot show -g "$RG" -n "$SNAP" \
  --query '{name:name,timeCreated:timeCreated,diskSizeGb:diskSizeGb,state:provisioningState,incremental:incremental}' \
  -o table
remote "cd ~/pubg-oracle && $COMPOSE start db"

echo
echo "== 3. simulate loss: drop the marker table, delete the marker file =="
remote 'bash -s' <<EOF
set -euo pipefail
$REMOTE exec -T db psql -U pubg -d pubg_oracle -v ON_ERROR_STOP=1 \
  -c 'DROP TABLE IF EXISTS azure_disk_marker;'
sudo rm -f /data/backups/marker.txt
echo "after loss: marker file present? \$([ -f /data/backups/marker.txt ] && echo yes || echo no)"
$REMOTE exec -T db psql -U pubg -d pubg_oracle -tAc \
  "SELECT to_regclass('public.azure_disk_marker') IS NOT NULL;"
EOF

echo
echo "== 4. restore: disk from snapshot, attach LUN 1, mount /restore =="
LOC="${LOC:-spaincentral}" SNAP="$SNAP" bash scripts/azure/03-disk.sh restore "$SNAP"

echo
echo "== 5. verify the restored copy =="
remote 'bash -s' <<'EOF'
set -euo pipefail
echo "-- marker file on the restored disk --"
sudo cat /restore/backups/marker.txt
sudo sha256sum /restore/backups/marker.txt
echo "-- marker row via a temporary postgres on /restore/postgres --"
sudo docker rm -f pg-restore-check >/dev/null 2>&1 || true
sudo docker run -d --name pg-restore-check --network none \
  -v /restore/postgres:/var/lib/postgresql/data \
  -e POSTGRES_PASSWORD=unused postgres:16.16-bookworm >/dev/null
for i in $(seq 1 30); do
  if sudo docker exec pg-restore-check pg_isready -U pubg -d pubg_oracle >/dev/null 2>&1; then break; fi
  sleep 1
done
sudo docker exec pg-restore-check psql -U pubg -d pubg_oracle -c 'SELECT * FROM azure_disk_marker;'
sudo docker rm -f pg-restore-check >/dev/null
echo "restore check complete"
EOF

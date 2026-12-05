#!/usr/bin/env bash
# 03-disk.sh - managed data disk, ext4 on /data, snapshot and restore.
# Azure bonus item 3a.
#
# Usage:
#   LOC=... bash scripts/azure/03-disk.sh                 # create + attach + format + mount
#   LOC=... bash scripts/azure/03-disk.sh snapshot        # snapshot the data disk
#   LOC=... bash scripts/azure/03-disk.sh restore <snap>  # new disk from snapshot, mount /restore
set -euo pipefail

# Git Bash on Windows rewrites /subscriptions/... arguments into C:/... paths.
export MSYS_NO_PATHCONV=1

RG="${RG:-rg-pubg-oracle-azure}"
LOC="${LOC:?set LOC}"
VM="${VM:-vm-pubg-oracle}"
DISK="${DISK:-disk-pubg-data}"
KEY="${KEY:-$HOME/.ssh/pubg-oracle-azure}"
TAGS=(project=cse363-bonus owner=student)
ACTION="${1:-create}"

SSH_TARGET() {
  local ip
  ip=$(az network public-ip show -g "$RG" -n "${PIP:-pip-pubg-oracle}" --query ipAddress -o tsv)
  echo "azureuser@$ip"
}
ssh_run() { ssh -i "$KEY" -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15 "$(SSH_TARGET)" "$@"; }

case "$ACTION" in
  create)
    echo "== create 4 GiB Standard SSD data disk =="
    az disk create -g "$RG" -n "$DISK" --size-gb 4 --sku StandardSSD_LRS \
      --tags "${TAGS[@]}" --output table

    echo "== attach as LUN 0 =="
    az vm disk attach -g "$RG" --vm-name "$VM" -n "$DISK" --lun 0 --output table

    echo "== format + mount on the VM =="
    ssh_run "lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT"
    DATA_DEV=$(ssh_run "lsblk -dpno NAME,SIZE,MOUNTPOINT | awk '\$2 == \"4G\" && \$3 == \"\" {print \$1; exit}'")
    echo "data device: $DATA_DEV"
    ssh_run "sudo bash -s -- '$DATA_DEV'" <<'REMOTE'
set -euo pipefail
DEV="$1"
if ! sudo blkid "$DEV" >/dev/null 2>&1; then
  sudo mkfs.ext4 -F "$DEV"
fi
UUID=$(sudo blkid -s UUID -o value "$DEV")
sudo mkdir -p /data
if ! grep -q "UUID=$UUID" /etc/fstab; then
  echo "UUID=$UUID /data ext4 defaults,nofail 0 2" | sudo tee -a /etc/fstab
fi
sudo mount -a
sudo mkdir -p /data/postgres /data/models /data/data /data/sessions /data/backups
sudo chown -R 999:999 /data/postgres
sudo chmod 700 /data/postgres
sudo chown -R 1000:1000 /data/models /data/data /data/sessions /data/backups
df -h /data
REMOTE
    ;;

  snapshot)
    STAMP=$(date -u +%Y%m%dT%H%M%SZ)
    SNAP="${SNAP:-snap-pubg-data-$STAMP}"
    DISK_ID=$(az disk show -g "$RG" -n "$DISK" --query id -o tsv)
    START=$(date +%s)
    echo "== snapshot $DISK -> $SNAP (started $(date -u)) =="
    az snapshot create -g "$RG" -n "$SNAP" --source "$DISK_ID" \
      --sku Standard_LRS --tags "${TAGS[@]}" --output table
    END=$(date +%s)
    az snapshot show -g "$RG" -n "$SNAP" \
      --query '{name:name,timeCreated:timeCreated,diskSizeGb:diskSizeGb,state:provisioningState,incremental:incremental}' \
      --output table
    echo "snapshot took $((END-START)) s"
    ;;

  restore)
    SNAP="${2:?pass the snapshot name}"
    DISK2="${DISK2:-disk-pubg-restore}"
    echo "== create $DISK2 from $SNAP =="
    az disk create -g "$RG" -n "$DISK2" --source "$SNAP" \
      --sku StandardSSD_LRS --size-gb 4 --tags "${TAGS[@]}" --output table
    az vm disk attach -g "$RG" --vm-name "$VM" -n "$DISK2" --lun 1 --output table
    ssh_run "lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT"
    REST_DEV=$(ssh_run "lsblk -dpno NAME,SIZE,MOUNTPOINT | awk '\$2 == \"4G\" && \$3 == \"\" {print \$1; exit}'")
    echo "restored device: $REST_DEV"
    # A disk restored from a snapshot is a block copy and keeps the source ext4
    # UUID, so mount it by the stable Azure LUN path instead of by UUID.
    ssh_run "sudo bash -s" <<'REMOTE'
set -euo pipefail
sudo mkdir -p /restore
if ! grep -q 'scsi1/lun1' /etc/fstab; then
  echo '/dev/disk/azure/scsi1/lun1 /restore ext4 defaults,nofail 0 2' | sudo tee -a /etc/fstab
fi
sudo mount -a
findmnt /restore
ls -la /restore
sudo ls -la /restore/postgres | head -20
REMOTE
    ;;

  *)
    echo "usage: $0 [create|snapshot|restore <snapshot>]" >&2
    exit 2
    ;;
esac

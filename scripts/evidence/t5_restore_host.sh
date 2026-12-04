#!/usr/bin/env bash
echo "### date"; date -u
echo "### lsblk (restored volume appears as a new 10G disk without a mount point)"; lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS
DEV=$(lsblk -dnpo NAME,MOUNTPOINTS | awk 'NF==1 && $1 ~ /nvme[2-9]n1$/ {print $1}' | head -1)
echo "restored device: $DEV"
sudo mkdir -p /mnt/recovery-test && sudo mount "$DEV" /mnt/recovery-test && echo "mounted $DEV at /mnt/recovery-test"
echo "### contents"; sudo ls /mnt/recovery-test; sudo ls -ld /mnt/recovery-test/postgres
echo "### start a throwaway postgres on the restored data dir (no network)"
docker run -d --name pg-t5-restore --network none -v /mnt/recovery-test/postgres:/var/lib/postgresql/data postgres:16.16-bookworm >/dev/null
for i in $(seq 1 40); do docker exec pg-t5-restore pg_isready >/dev/null 2>&1 && break; sleep 2; done
sleep 2
echo "### postgres startup log (crash recovery of a crash-consistent snapshot)"
docker logs pg-t5-restore 2>&1 | grep -E "interrupted|not properly shut down|redo|ready to accept|automatic recovery" | sed -E 's/^[0-9-]+ [0-9:.]+ UTC //'
U=$(sudo grep '^POSTGRES_USER=' ~/pubg-oracle/.env | cut -d= -f2); D=$(sudo grep '^POSTGRES_DB=' ~/pubg-oracle/.env | cut -d= -f2)
echo "### read the synthetic record from the restored volume"
docker exec pg-t5-restore psql -U "$U" -d "$D" -c "select id,user_id,name,max_price_egp,created_at from user_alert_rules where user_id='t3-synthetic'"
echo "### cleanup: stop throwaway container, unmount"
docker rm -f pg-t5-restore >/dev/null && sudo umount /mnt/recovery-test && echo "container removed, volume unmounted"

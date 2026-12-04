# 10 — T5: EBS snapshot of the running database, restore, read record

- **Date:** 2026-12-04 13:02–13:14 UTC
- **Run from:** operator laptop (AWS CLI) and EC2 over SSH
- **Evidence type:** measured (real command output, copied unedited except masking)
- **Result:** PASS — Postgres ran crash recovery on the snapshot and the record is readable

## Commands

```bash
aws ec2 create-snapshot --volume-id vol-07379544f7a798551 ...
aws ec2 create-volume --snapshot-id <snap> --volume-type gp3 --availability-zone us-east-1a ...
aws ec2 attach-volume --volume-id <vol> --instance-id i-0a52583fd325b9e87 --device /dev/sdg
# on EC2: bash scripts/evidence/t5_restore_host.sh  (mount, throwaway postgres without network, query, unmount)
aws ec2 detach-volume --volume-id <vol>
```

## Output: AWS CLI

```text
### date
Fri Dec  4 13:02:37 UTC 2026
AZ=us-east-1a
### aws ec2 create-snapshot (db running: crash-consistent)
SnapshotId=snap-019dd6a7e93e280d2
snap-019dd6a7e93e280d2	completed	10	2026-12-04T13:02:41.127000+00:00
### aws ec2 create-volume from snapshot
VolumeId=vol-063786c935f8a2fbe
### aws ec2 attach-volume as /dev/sdg

aws: [ERROR]: An error occurred (InvalidParameterValue) when calling the AttachVolume operation: Value (C:/Program Files/Git/dev/sdg) for parameter device is invalid. C:/Program Files/Git/dev/sdg is not a valid EBS device name.
### aws ec2 attach-volume --device /dev/sdg (retry; first attempt failed: Git Bash rewrote the device path)
attaching
vol-063786c935f8a2fbe	in-use	attached	/dev/sdg	snap-019dd6a7e93e280d2
### aws ec2 detach-volume (test volume kept, not deleted)
detaching
vol-07379544f7a798551	10	in-use	i-0a52583fd325b9e87
vol-063786c935f8a2fbe	10	available	None
vol-07379544f7a798551	10	in-use	i-0a52583fd325b9e87
snap-0ed20ce8f336d7271	10	completed	2026-11-26T15:42:09.759000+00:00	pubg-oracle recovery evidence
snap-019dd6a7e93e280d2	10	completed	2026-12-04T13:02:41.127000+00:00	pubg-oracle T5 postgres recovery test
```

## Output: on the instance

```text
### date
Fri Dec  4 13:13:09 UTC 2026
### lsblk (restored volume appears as a new 10G disk without a mount point)
NAME          SIZE TYPE FSTYPE MOUNTPOINTS
nvme0n1         8G disk        
├─nvme0n1p1     8G part xfs    /
├─nvme0n1p127   1M part        
└─nvme0n1p128  10M part vfat   /boot/efi
nvme1n1        10G disk ext4   /mnt/pubg-data
nvme2n1        10G disk ext4   
restored device: /dev/nvme2n1
mounted /dev/nvme2n1 at /mnt/recovery-test
### contents
backups
data
lost+found
models
postgres
sessions
drwx------. 19 systemd-oom systemd-oom 4096 Dec  4 13:00 /mnt/recovery-test/postgres
### start a throwaway postgres on the restored data dir (no network)
### postgres startup log (crash recovery of a crash-consistent snapshot)
[34] LOG:  database system was interrupted; last known up at 2026-12-04 13:00:55 UTC
[34] LOG:  database system was not properly shut down; automatic recovery in progress
[34] LOG:  redo starts at 0/1A04938
[34] LOG:  redo done at 0/1A07948 system usage: CPU: user: 0.00 s, system: 0.00 s, elapsed: 0.00 s
[32] LOG:  checkpoint complete: wrote 8 buffers (0.0%); 0 WAL file(s) added, 0 removed, 0 recycled; write=0.006 s, sync=0.006 s, total=0.023 s; sync files=6, longest=0.004 s, average=0.001 s; distance=12 kB, estimate=12 kB; lsn=0/1A07980, redo lsn=0/1A07980
[1] LOG:  database system is ready to accept connections
### read the synthetic record from the restored volume
 id |   user_id    |        name        | max_price_egp |         created_at         
----+--------------+--------------------+---------------+----------------------------
  2 | t3-synthetic | persistence-marker |        1234.5 | 2026-12-04 13:00:43.703792
(1 row)

### cleanup: stop throwaway container, unmount
container removed, volume unmounted
```

## Notes

- The snapshot was taken while the database was running, so it is **crash-consistent**, not
  application-consistent: Postgres had to replay WAL ("not properly shut down; automatic recovery in
  progress", "redo done"). For a clean copy use the pg_dump backup ([08-backup-restore.md](08-backup-restore.md))
  or stop `db` before the snapshot.
- The test volume `vol-063786c935f8a2fbe` (detached) and snapshot `snap-019dd6a7e93e280d2` were **kept**, not
  deleted; delete them after review to stop the small EBS charge.

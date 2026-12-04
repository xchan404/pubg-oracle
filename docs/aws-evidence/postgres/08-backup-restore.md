# 08 — Backup: pg_dump to S3, restore into a throwaway container

- **Date:** 2026-12-04 13:02 UTC
- **Run from:** EC2 over SSH
- **Evidence type:** measured (real command output, copied unedited except masking)
- **Result:** PASS — dump uploaded (versioned), restored, 13/13 tables match, synthetic marker present

## Commands

```bash
bash scripts/evidence/backup_restore_check.sh   # backup_pg.sh, download from S3, pg_restore, compare counts
```

## Output

```text
### date
Fri Dec  4 13:02:05 UTC 2026
### step 1: bash scripts/backup_pg.sh
dump: /mnt/pubg-data/backups/pubg_oracle_20261204T130205Z.dump (36K)
---------------------------------------------------------------------
|                            HeadObject                             |
+-----------+-------------------------------------------------------+
|  Key      |  backups/postgres/pubg_oracle_20261204T130205Z.dump   |
|  Size     |  35923                                                |
|  VersionId|  VV6LpwJNEMJeL8HvxSZ8xgUShR8DuShQ                     |
+-----------+-------------------------------------------------------+
backup OK
### step 2: download the newest dump back from S3: backups/postgres/pubg_oracle_20261204T130205Z.dump
-rw-rw-r--. 1 ec2-user ec2-user 35923 Dec  4 13:02 /tmp/pgrestore/restore.dump
### step 3: restore into a throwaway Postgres container (no network, deleted afterwards)
pg_restore exit=0
### step 4: row counts, live db vs restored copy
table                  live  restored  status
ads                       0         0  OK
channels                  0         0  OK
checkpoints               0         0  OK
credit_ledger             0         0  OK
deal_feedback             0         0  OK
market_stats              0         0  OK
parsed_accounts           0         0  OK
payments                  0         0  OK
raw_messages              0         0  OK
subscriptions             0         0  OK
usage_events              0         0  OK
user_alert_rules          1         1  OK
users                     0         0  OK
### step 5: synthetic marker in the restored copy
 id |   user_id    |        name        | max_price_egp 
----+--------------+--------------------+---------------
  2 | t3-synthetic | persistence-marker |        1234.5
(1 row)

throwaway container and temp files removed
RESULT: PASS
```

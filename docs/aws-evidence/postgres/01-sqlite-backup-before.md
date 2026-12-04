# 01 — SQLite backup and BEFORE state

- **Date:** 2026-12-04 12:24–12:30 UTC
- **Run from:** EC2 i-0a52583fd325b9e87 over SSH, and the operator laptop
- **Evidence type:** measured (real command output, copied unedited except masking)
- **Result:** PASS — backup integrity ok, uploaded to S3 (versioned); the live SQLite file is left untouched as the rollback copy

## Commands

```bash
# on EC2 (scheduler and bot stopped for the backup, started again right after)
docker compose -f docker-compose.yml -f compose.aws.yaml ps
du -sh /mnt/pubg-data/data
sqlite3 /mnt/pubg-data/data/raw/sqlite/pubg_accounts.db ".backup '/mnt/pubg-data/backups/pubg_accounts_pre_pg_20261204T122814Z.db'"
sqlite3 <backup> "PRAGMA integrity_check"
for t in <tables>; do sqlite3 <backup> "select count(*) from \"$t\""; done
aws s3 cp <backup> s3://pubg-oracle-cse363-<account-id>/backups/sqlite/
aws s3api head-object --bucket pubg-oracle-cse363-<account-id> --key backups/sqlite/<file>
# on the laptop
aws ec2 describe-security-groups --group-ids sg-0a3c55542b8ad80a4 ...
```

## Output: docker compose ps (before, 12:24 UTC)

```text
NAME                      IMAGE                   SERVICE     STATUS                          PORTS
pubg-oracle-api-1         pubg-oracle-api         api         Up 25 minutes (healthy)         8000/tcp
pubg-oracle-bot-1         pubg-oracle-bot         bot         Restarting (1) 21 seconds ago
pubg-oracle-caddy-1       caddy:2                 caddy       Up 25 minutes                   0.0.0.0:80->80/tcp, [::]:80->80/tcp, 0.0.0.0:443->443/tcp, [::]:443->443/tcp, 443/udp, 2019/tcp
pubg-oracle-mcp-1         pubg-oracle-mcp         mcp         Up 25 minutes (healthy)         8000-8001/tcp
pubg-oracle-scheduler-1   pubg-oracle-scheduler   scheduler   Up 25 minutes (healthy)         8000/tcp
```

## Output: data folder size (before)

```text
196K	/mnt/pubg-data/data
```

## Output: backup, integrity check, row counts

```text
backup=/mnt/pubg-data/backups/pubg_accounts_pre_pg_20261204T122814Z.db
-rw-r--r--. 1 ec2-user ec2-user 172032 Dec  4 12:28 /mnt/pubg-data/backups/pubg_accounts_pre_pg_20261204T122814Z.db
ea1b2908df9793a3232f80e4f1c27907e44f65a1d5e6311a600ad2de9d2b4ce4  /mnt/pubg-data/backups/pubg_accounts_pre_pg_20261204T122814Z.db
integrity=ok
ads 0
channels 0
checkpoints 0
credit_ledger 0
deal_feedback 0
market_stats 0
parsed_accounts 0
payments 0
raw_messages 0
subscriptions 0
usage_events 0
user_alert_rules 0
users 0
```

## Output: S3 upload (head-object: SSE, size, version id)

```text
AES256	172032	VF21IzipEWZOd8SXkOv_Yl9aja0NWiLC
```

## Output: security group rules (before)

```text
-------------------------------------------------------
|               DescribeSecurityGroups                |
+--------------------+-------+-------+--------+-------+
|        Cidr        | Desc  | From  | Proto  |  To   |
+--------------------+-------+-------+--------+-------+
|  0.0.0.0/0         |  None |  80   |  tcp   |  80   |
|  196.155.70.181/32 |  None |  22   |  tcp   |  22   |
|  0.0.0.0/0         |  None |  443  |  tcp   |  443  |
+--------------------+-------+-------+--------+-------+
```

## Notes

- The production SQLite database had **0 rows in all 13 tables**. The deployed stack had never been loaded
  with scraped data, so the production migration moves the schema and no rows. The data-volume test of the
  migration script was therefore run locally on a copy of the development dataset (56,006 listings), see
  [03-migration-local-test.md](03-migration-local-test.md).
- The SQLite file stays at `/mnt/pubg-data/data/raw/sqlite/pubg_accounts.db` for rollback. Its sha256 at 12:28 UTC
  (`ad098e32…821ef`, printed above) was the same at 13:44 UTC ([11-t2-logs-sqlite-recheck.md](11-t2-logs-sqlite-recheck.md)),
  so the migration did not modify it. The backup file has a different sha256 (a `.backup` writes a new file);
  it passed `integrity_check`, has the same 13 tables, and is in S3 (versioned).
- The block above was copied from the console of the run; file 11 repeats the read-only parts (integrity,
  row counts, sha256, S3 head-object) as a separate raw capture.

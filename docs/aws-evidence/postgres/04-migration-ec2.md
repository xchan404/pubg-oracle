# PART 3 — Migration on EC2 (production SQLite backup -> db container)

- **Date:** 2026-12-04 12:38 UTC
- **Run from:** EC2 over SSH
- **Evidence type:** measured (real command output, copied unedited except masking)
- **Result:** PASS — schema created, 13/13 tables match (0 = 0 rows), sequences reset

## Commands

```bash
bash scripts/aws/deploy_postgres.sh        # /mnt/pubg-data/postgres 999:999 mode 700; POSTGRES_* into .env (not printed)
docker compose -f docker-compose.yml -f compose.aws.yaml up -d db   # wait for (healthy)
docker compose -f docker-compose.yml -f compose.aws.yaml run --rm --no-deps \
  -v /mnt/pubg-data/backups:/backups:ro api \
  python scripts/migrate_sqlite_to_postgres.py --source /backups/pubg_accounts_pre_pg_20261204T122814Z.db
```

## Output: output

```text
 Container pubg-oracle-db-1 Starting 
 Container pubg-oracle-db-1 Started 
db=healthy
drwx------. 19 systemd-oom systemd-oom 4096 Dec  4 12:38 /mnt/pubg-data/postgres
PG_VERSION
base
global
pg_commit_ts
pg_dynshmem
 Container pubg-oracle-api-run-7bcf72f49a60 Creating 
 Container pubg-oracle-api-run-7bcf72f49a60 Created 
[migrate] source : /backups/pubg_accounts_pre_pg_20261204T122814Z.db (read-only)
[migrate] target : postgresql+psycopg://pubg:***@db:5432/pubg_oracle
[migrate] anonymize=no truncate=False batch=2000
[migrate] ads                read        0
[migrate] channels           read        0
[migrate] checkpoints        read        0
[migrate] deal_feedback      read        0
[migrate] market_stats       read        0
[migrate] parsed_accounts    read        0
[migrate] raw_messages       read        0
[migrate] user_alert_rules   read        0
[migrate] users              read        0
[migrate] credit_ledger      read        0
[migrate] payments           read        0
[migrate] subscriptions      read        0
[migrate] usage_events       read        0
[migrate] sequences reset: ads, channels, deal_feedback, market_stats, parsed_accounts, user_alert_rules, users, credit_ledger, payments, subscriptions, usage_events
[migrate] copy time: 0.0s

[verify] table               sqlite   postgres  status
[verify] ads                       0          0  OK
[verify] channels                  0          0  OK
[verify] checkpoints               0          0  OK
[verify] deal_feedback             0          0  OK
[verify] market_stats              0          0  OK
[verify] parsed_accounts           0          0  OK
[verify] raw_messages              0          0  OK
[verify] user_alert_rules          0          0  OK
[verify] users                     0          0  OK
[verify] credit_ledger             0          0  OK
[verify] payments                  0          0  OK
[verify] subscriptions             0          0  OK
[verify] usage_events              0          0  OK

[verify] spot checks (min/max/sum of key columns)
[verify] checkpoints.last_scraped_message_id.min: sqlite=None postgres=None OK
[verify] checkpoints.last_scraped_message_id.max: sqlite=None postgres=None OK
[verify] checkpoints.last_scraped_message_id.sum: sqlite=None postgres=None OK
[verify] parsed_accounts.id.min: sqlite=None postgres=None OK
[verify] parsed_accounts.id.max: sqlite=None postgres=None OK
[verify] parsed_accounts.message_id.min: sqlite=None postgres=None OK
[verify] parsed_accounts.message_id.max: sqlite=None postgres=None OK
[verify] parsed_accounts.message_id.sum: sqlite=None postgres=None OK
[verify] parsed_accounts.price_egp.min: sqlite=None postgres=None OK
[verify] parsed_accounts.price_egp.max: sqlite=None postgres=None OK
[verify] parsed_accounts.price_egp.sum: sqlite=None postgres=None OK
[verify] raw_messages.message_id.min: sqlite=None postgres=None OK
[verify] raw_messages.message_id.max: sqlite=None postgres=None OK
[verify] raw_messages.message_id.sum: sqlite=None postgres=None OK
[verify] raw_messages.date.min: sqlite=None postgres=None OK
[verify] raw_messages.date.max: sqlite=None postgres=None OK

[migrate] RESULT: PASS
```

## Notes

- `systemd-oom` is how Amazon Linux 2023 names uid 999 on the host; inside the container it is the `postgres` user.

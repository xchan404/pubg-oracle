# 05 — T6 allowed path and inside isolation checks (EC2 host)

- **Date:** 2026-12-04 12:57 UTC
- **Run from:** EC2 over SSH
- **Evidence type:** measured (real command output, copied unedited except masking)
- **Result:** PASS — api reaches db:5432; db publishes nothing; nothing listens on 5432/8000/8001 on the host

## Commands

```bash
bash scripts/evidence/isolation_inside.sh   # each command is shown as a ### heading in the output
```

## Output

```text
### date
Fri Dec  4 12:57:48 UTC 2026
### docker compose ps
NAME                      IMAGE                     STATUS                          PORTS
pubg-oracle-api-1         pubg-oracle-api           Up 5 minutes (healthy)          8000/tcp
pubg-oracle-bot-1         pubg-oracle-bot           Restarting (1) 47 seconds ago   
pubg-oracle-caddy-1       caddy:2                   Up 5 minutes                    0.0.0.0:80->80/tcp, [::]:80->80/tcp, 0.0.0.0:443->443/tcp, [::]:443->443/tcp, 443/udp, 2019/tcp
pubg-oracle-db-1          postgres:16.16-bookworm   Up 5 minutes (healthy)          5432/tcp
pubg-oracle-mcp-1         pubg-oracle-mcp           Up About a minute (healthy)     8000-8001/tcp
pubg-oracle-scheduler-1   pubg-oracle-scheduler     Up 5 minutes (healthy)          8000/tcp
### connections per container (pg_stat_activity)
 application_name | state  | count 
------------------+--------+-------
 api              | idle   |     1
 psql             | active |     1
 scheduler        | idle   |     1
(3 rows)

### server version
                                                           version                                                            
------------------------------------------------------------------------------------------------------------------------------
 PostgreSQL 16.16 (Debian 16.16-1.pgdg12+1) on x86_64-pc-linux-gnu, compiled by gcc (Debian 12.2.0-14+deb12u1) 12.2.0, 64-bit
(1 row)

### db container mounts
bind /mnt/pubg-data/postgres -> /var/lib/postgresql/data

### inside: api -> db:5432 (SQLAlchemy engine used by the app)
postgresql db 5432
('pubg', 5432, datetime.datetime(2026, 12, 4, 12, 57, 50, 864155, tzinfo=zoneinfo.ZoneInfo(key='Etc/UTC')))
### inside: pg_isready -h db -p 5432
db:5432 - accepting connections
### docker compose port db 5432
:0
exit=0
### docker port pubg-oracle-db-1 (empty = nothing published)
### ss -ltn on host, filtered for 5432/8000/8001
no host listener on 5432, 8000 or 8001
### ss -ltn on host (all TCP listeners)
State  Recv-Q Send-Q Local Address:Port  Peer Address:Port
LISTEN 0      4096         0.0.0.0:443        0.0.0.0:*   
LISTEN 0      4096       127.0.0.1:33311      0.0.0.0:*   
LISTEN 0      4096         0.0.0.0:80         0.0.0.0:*   
LISTEN 0      128          0.0.0.0:22         0.0.0.0:*   
LISTEN 0      4096            [::]:443           [::]:*   
LISTEN 0      4096            [::]:80            [::]:*   
LISTEN 0      128             [::]:22            [::]:*   
### scheduler logs (last 20)
scheduler-1  | 
scheduler-1  | [2026-12-04 12:52:26] === scheduler cycle start ===
scheduler-1  | [freshness] status=empty last=None 24h=0 channels_24h=0
scheduler-1  | [freshness] WARNING: listings are stale — is the scraper running?
scheduler-1  | Traceback (most recent call last):
scheduler-1  |   File "/app/ops/scheduler.py", line 43, in run_cycle
scheduler-1  |     report = build_training_dataset()
scheduler-1  |              ^^^^^^^^^^^^^^^^^^^^^^^^
scheduler-1  |   File "/app/ml/dataset_builder.py", line 40, in build_training_dataset
scheduler-1  |     raise FileNotFoundError(f"Base dataset missing: {base_csv}")
scheduler-1  | FileNotFoundError: Base dataset missing: data/parsed/csv/all_parsed_accounts.csv
scheduler-1  | [dataset] FAILED: Base dataset missing: data/parsed/csv/all_parsed_accounts.csv
scheduler-1  | ============================================================
scheduler-1  |    PUBG Market Intelligence - Retraining & Drift Monitor
scheduler-1  | ============================================================
scheduler-1  | [ERROR] Failed to count CSV dataset rows: Dataset CSV not found at: /app/data/parsed/csv/all_parsed_accounts.csv
scheduler-1  | [INFO] Skipping retrain check — dataset CSV not available.
scheduler-1  | [lifecycle] already ran today — skipping
scheduler-1  | [2026-12-04 12:52:35] === scheduler cycle done ===
scheduler-1  | [ops-scheduler] sleeping 359.9 min
### bot state
restarting restarts=14 exit=1
### table write counters (pg_stat_user_tables)
     relname      | n_tup_ins | n_tup_upd | n_tup_del | n_live_tup 
------------------+-----------+-----------+-----------+------------
 ads              |         0 |         0 |         0 |          0
 channels         |         0 |         0 |         0 |          0
 checkpoints      |         0 |         0 |         0 |          0
 credit_ledger    |         0 |         0 |         0 |          0
 deal_feedback    |         0 |         0 |         0 |          0
 market_stats     |         0 |         0 |         0 |          0
 parsed_accounts  |         0 |         0 |         0 |          0
 payments         |         0 |         0 |         0 |          0
 raw_messages     |         0 |         0 |         0 |          0
 subscriptions    |         0 |         0 |         0 |          0
 usage_events     |         0 |         0 |         0 |          0
 user_alert_rules |         1 |         0 |         1 |          0
 users            |         0 |         0 |         0 |          0
(13 rows)

### memory
               total        used        free      shared  buff/cache   available
Mem:             913         377          95           4         439         394
Swap:           1535         333        1202
```

## Notes

- `docker compose port db 5432` prints `:0` (no host binding) and `docker port` prints nothing.
- Host listeners are only 22, 80, 443 and a Docker-internal 127.0.0.1 port.
- Scheduler: connects to PostgreSQL (`application_name=scheduler` in `pg_stat_activity`) and its freshness
  query reads `raw_messages`; its cycle wrote **no rows** because the dataset CSV is missing (same message as
  before the migration). A scheduler write to PostgreSQL is therefore **NOT VERIFIED**.
- Bot: `Restarting (1)` because Telegram credentials are placeholders (see T2).

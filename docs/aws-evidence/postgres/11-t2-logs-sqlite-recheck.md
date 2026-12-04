# 11 — T2 logs, memory, and re-check of the SQLite backup

- **Date:** 2026-12-04 13:44 UTC
- **Run from:** EC2 over SSH
- **Evidence type:** measured (real command output, copied unedited except masking)
- **Result:** PASS — db/api healthy with logs; live SQLite file unchanged since 12:28 UTC; backup integrity ok and in S3

## Commands

```bash
bash scripts/evidence/capture_t2_sqlite.sh
```

## Output

```text
### date
Fri Dec  4 13:44:08 UTC 2026
### deployed commit
94f049d chore(evidence): commit the helper scripts behind the PostgreSQL evidence
### docker compose ps
NAME                      IMAGE                     STATUS                            PORTS
pubg-oracle-api-1         pubg-oracle-api           Up 2 minutes (healthy)            8000/tcp
pubg-oracle-bot-1         pubg-oracle-bot           Up 2 seconds (health: starting)   8000/tcp
pubg-oracle-caddy-1       caddy:2                   Up 51 minutes                     0.0.0.0:80->80/tcp, [::]:80->80/tcp, 0.0.0.0:443->443/tcp, [::]:443->443/tcp, 443/udp, 2019/tcp
pubg-oracle-db-1          postgres:16.16-bookworm   Up 43 minutes (healthy)           5432/tcp
pubg-oracle-mcp-1         pubg-oracle-mcp           Up About a minute (healthy)       8000-8001/tcp
pubg-oracle-scheduler-1   pubg-oracle-scheduler     Up About a minute (healthy)       8000/tcp
### docker compose logs --tail 15 db
db-1  | 
db-1  | PostgreSQL Database directory appears to contain a database; Skipping initialization
db-1  | 
db-1  | 2026-12-04 13:00:55.537 UTC [1] LOG:  starting PostgreSQL 16.16 (Debian 16.16-1.pgdg12+1) on x86_64-pc-linux-gnu, compiled by gcc (Debian 12.2.0-14+deb12u1) 12.2.0, 64-bit
db-1  | 2026-12-04 13:00:55.538 UTC [1] LOG:  listening on IPv4 address "0.0.0.0", port 5432
db-1  | 2026-12-04 13:00:55.538 UTC [1] LOG:  listening on IPv6 address "::", port 5432
db-1  | 2026-12-04 13:00:55.543 UTC [1] LOG:  listening on Unix socket "/var/run/postgresql/.s.PGSQL.5432"
db-1  | 2026-12-04 13:00:55.553 UTC [29] LOG:  database system was shut down at 2026-12-04 13:00:44 UTC
db-1  | 2026-12-04 13:00:55.561 UTC [1] LOG:  database system is ready to accept connections
db-1  | 2026-12-04 13:05:55.656 UTC [27] LOG:  checkpoint starting: time
db-1  | 2026-12-04 13:05:58.206 UTC [27] LOG:  checkpoint complete: wrote 28 buffers (0.3%); 0 WAL file(s) added, 0 removed, 0 recycled; write=2.531 s, sync=0.003 s, total=2.554 s; sync files=14, longest=0.003 s, average=0.001 s; distance=12 kB, estimate=12 kB; lsn=0/1A079B8, redo lsn=0/1A07980
### docker compose logs --tail 15 api
api-1  | INFO:     Started server process [1]
api-1  | INFO:     Waiting for application startup.
api-1  | INFO:     Application startup complete.
api-1  | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
api-1  | INFO:     127.0.0.1:34774 - "GET /healthz HTTP/1.1" 200 OK
api-1  | INFO:     127.0.0.1:41380 - "GET /healthz HTTP/1.1" 200 OK
api-1  | INFO:     127.0.0.1:32926 - "GET /healthz HTTP/1.1" 200 OK
api-1  | INFO:     127.0.0.1:46610 - "GET /healthz HTTP/1.1" 200 OK
### healthcheck state
/pubg-oracle-db-1 healthy
/pubg-oracle-api-1 healthy
/pubg-oracle-mcp-1 healthy
/pubg-oracle-scheduler-1 healthy
### free -m
               total        used        free      shared  buff/cache   available
Mem:             913         427          69           2         416         345
Swap:           1535         391        1144
### swapon --show
NAME      TYPE SIZE   USED PRIO
/swapfile file 1.5G 391.9M   -2
### SQLite: sha256 of the live file (12:28 UTC value was ad098e32...821ef) and of the backup
ad098e32991147b3237d21cd975b27807c4ba35726fd4bf955fa7477999821ef  /mnt/pubg-data/data/raw/sqlite/pubg_accounts.db
ea1b2908df9793a3232f80e4f1c27907e44f65a1d5e6311a600ad2de9d2b4ce4  /mnt/pubg-data/backups/pubg_accounts_pre_pg_20261204T122814Z.db
### SQLite backup: integrity_check
ok
### SQLite backup: row counts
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
### S3 object of the backup (head-object)
----------------------------------------------------------
|                       HeadObject                       |
+--------+---------+-------------------------------------+
|   SSE  |  Size   |              VersionId              |
+--------+---------+-------------------------------------+
|  AES256|  172032 |  VF21IzipEWZOd8SXkOv_Yl9aja0NWiLC   |
+--------+---------+-------------------------------------+
```

## Notes

- Memory with all six containers on the final code: 427 MiB RAM used plus 391 MiB swap.

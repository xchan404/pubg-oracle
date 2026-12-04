# PostgreSQL migration — evidence (2026-12-04)

All files are real command output captured on 2026-12-04 (UTC unless stated). The AWS account id is masked as
`<account-id>`; no passwords or tokens appear (the Postgres password was generated on the instance and never
printed). Evidence type for every file: **measured**.

| # | What | Result | File |
|---|---|---|---|
| 1 | SQLite `.backup`, `integrity_check`, row counts, S3 upload; BEFORE `compose ps`, SG, data size | PASS | [01-sqlite-backup-before.md](01-sqlite-backup-before.md) |
| 2 | DB-backed endpoints before vs after (byte comparison), `/mcp` 401 | PASS | [02-endpoints-before-after.md](02-endpoints-before-after.md) |
| 3 | Migration script on a 56,006-row local copy: copy, idempotent re-run, anonymized copy | PASS | [03-migration-local-test.md](03-migration-local-test.md) |
| 4 | Migration on EC2 from the production SQLite backup | PASS (0 rows: production DB was empty) | [04-migration-ec2.md](04-migration-ec2.md) |
| 5 | Inside: api → db:5432, nothing published, host listeners, connections, scheduler/bot logs | PASS (scheduler write NOT VERIFIED) | [05-isolation-inside.md](05-isolation-inside.md) |
| 6 | Outside: 5432 / 8000 / 8001 time out, 443 open; SG after | PASS | [06-isolation-outside.md](06-isolation-outside.md) |
| 7 | MCP read token refused for writes; write token → row in PostgreSQL → deleted | PASS | [07-mcp-write-to-postgres.md](07-mcp-write-to-postgres.md) |
| 8 | `scripts/backup_pg.sh` → S3 → `pg_restore` in a throwaway container, counts compared | PASS | [08-backup-restore.md](08-backup-restore.md) |
| 9 | T3: record survives `--force-recreate` of db and api | PASS | [09-t3-persistence.md](09-t3-persistence.md) |
| 10 | T5: EBS snapshot of the running DB → new volume → record read | PASS | [10-t5-ebs-snapshot-restore.md](10-t5-ebs-snapshot-restore.md) |

## Incident during the deploy (2026-12-04 about 12:39–12:53 UTC)

- **What happened:** after `docker compose up -d` started all six containers, SSH stopped answering
  ("Connection timed out during banner exchange") although the AWS status checks stayed `ok`.
- **Diagnosis:** the `t3.micro` has 913 MiB RAM and swap was not active (`swapon` later found an existing
  `/swapfile` that was not enabled). With all six containers running after the recovery, `free -m` showed
  439 MiB RAM **plus** 350 MiB swap in use (12:54 UTC), i.e. the stack needs more than the RAM alone.
  Starting everything at once without swap therefore most likely exhausted memory (inferred from these
  numbers and the symptoms; no OOM log line was captured).
- **Recovery:** `aws ec2 reboot-instances` (keeps the public IP and all data), then enabled the existing
  `/swapfile` (1.5 GiB on the root volume; `swapon`, listed in `/etc/fstab`). After the reboot all services
  came back healthy; at 12:57 UTC 377 MiB RAM and 333 MiB swap were in use.
- **Root cause found afterwards:** the runbook ([../../DEPLOYMENT.md](../../DEPLOYMENT.md), 2026-11-30) created
  `/swapfile` but did not add it to `/etc/fstab`, so swap was off after the lab restart on 2026-12-04. The
  runbook now adds the fstab line, and the instance has it.
- **Follow-up:** keep swap enabled; see the README limitations.

## Not done here

- T6c (SSH from a non-allowed IP) — needs another network: [../tests/T6c.md](../tests/T6c.md).
- DuckDNS still points at the old IP `3.88.249.194`; HTTPS checks used `curl --resolve` to the current IP
  `44.205.251.244`. Updating the A record needs the owner's DuckDNS account.

# Evidence helper scripts

The scripts that produced the outputs in [docs/aws-evidence/postgres/](../../docs/aws-evidence/postgres/README.md).
Run them on the EC2 instance from the repo root (`bash scripts/evidence/<name>.sh`). They print no secrets: the
Postgres password stays in `.env`, and temporary MCP tokens live only in shell variables.

| Script | Evidence file | What it does | Changes data? |
|---|---|---|---|
| `isolation_inside.sh` | 05 | compose ps, pg_stat_activity, api → db:5432, `docker compose port`, `ss -ltn`, logs | no |
| `mcp_write_check.sh` | 07 | adds two temporary MCP tokens, read-token deny, write + delete of one alert rule, restores `.env`, revoke check | writes one row and deletes it; recreates `mcp` twice |
| `backup_restore_check.sh` | 08 | `scripts/backup_pg.sh`, download from S3, `pg_restore` into a throwaway container, row-count compare | uploads one dump to S3 |
| `t3_persistence.sh` | 09 | saves a synthetic `user_alert_rules` row, force-recreates `db` and `api`, reads it back | adds one synthetic row |
| `t5_restore_host.sh` | 10 | host part of T5: mount the restored volume, throwaway Postgres on it, read the record (AWS CLI part is in file 10) | no (works on the copy) |
| `capture_t2_sqlite.sh` | 11 | T2 logs of `db`/`api`, memory, and a re-check of the SQLite backup (sha256, integrity, row counts, S3 object) | no |
| `stopstart_check.sh` | 12 | after an EC2 stop/start: swap, compose ps, reads the T3 record (AWS CLI part is in file 12) | no |

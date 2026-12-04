# 13 — Test runs (final code, commit 957c93e)

- **Date:** 2026-12-04, before 13:39 UTC (exact time not recorded), on the code later committed as 957c93e
- **Run from:** operator laptop, Python 3.12.3, Windows 11
- **Evidence type:** measured (last lines of the real pytest output)
- **Result:** PASS — default suite 242 passed, 11 skipped; PostgreSQL suite 11 passed

## Commands

```bash
python -m pytest -q
docker run -d --name pg-throwaway -e POSTGRES_USER=pubg -e POSTGRES_PASSWORD=<random> -e POSTGRES_DB=pubg_test   -p 127.0.0.1:55432:5432 postgres:16.16-bookworm
TEST_DATABASE_URL=postgresql+psycopg://pubg:<pw>@127.0.0.1:55432/pubg_test python -m pytest -m postgres -v
```

## Output: default suite (SQLite; the 11 PostgreSQL tests skip without TEST_DATABASE_URL)

```text
242 passed, 11 skipped, 1 warning in 15.35s
```

## Output: PostgreSQL integration suite (real PostgreSQL 16.16)

```text
tests/test_postgres_integration.py::test_backend_is_postgres_with_psycopg3 PASSED [  9%]
tests/test_postgres_integration.py::test_schema_created_from_models PASSED [ 18%]
tests/test_postgres_integration.py::test_init_db_is_idempotent PASSED    [ 27%]
tests/test_postgres_integration.py::test_checkpoint_upsert PASSED        [ 36%]
tests/test_postgres_integration.py::test_save_message_bools_and_dedup PASSED [ 45%]
tests/test_postgres_integration.py::test_big_telegram_chat_id PASSED     [ 54%]
tests/test_postgres_integration.py::test_freshness_and_enrichment_on_postgres PASSED [ 63%]
tests/test_postgres_integration.py::test_repair_prices_transaction PASSED [ 72%]
tests/test_postgres_integration.py::test_repair_prices_apply_to_db PASSED [ 81%]
tests/test_postgres_integration.py::test_concurrent_checkpoint_writers PASSED [ 90%]
tests/test_postgres_integration.py::test_migration_detects_clashing_rows PASSED [100%]
===================== 11 passed, 242 deselected in 8.19s ======================
```

For comparison, `main` (commit 451efbe) gave `221 passed, 1 warning in 14.63s` on the same machine.

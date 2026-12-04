# PART 3 — Migration script tested locally (56,006-row copy)

- **Date:** 2026-12-04 12:32–12:46 UTC
- **Run from:** operator laptop, throwaway postgres:16.16-bookworm container on 127.0.0.1:55432
- **Evidence type:** measured (real command output, copied unedited except masking)
- **Result:** PASS — counts and spot checks match; re-run adds nothing; anonymized copy has 0 raw handles/links

## Commands

```bash
python -c "sqlite3 backup API: data/raw/sqlite/pubg_accounts.db -> local_copy.db"
python scripts/migrate_sqlite_to_postgres.py --source local_copy.db --target postgresql+psycopg://pubg:***@127.0.0.1:55432/mig_plain
python scripts/migrate_sqlite_to_postgres.py --source local_copy.db --target .../mig_plain        # second run: idempotency
ANON_SALT=<random> python scripts/migrate_sqlite_to_postgres.py --source local_copy.db --target .../mig_anon --anonymize --truncate
psql: count rows that still contain a raw @handle / t.me link / wa.me link after anonymization
```

## Output: run 1 (plain copy)

```text
[migrate] source : C:\Users\n\AppData\Local\Temp\claude\ae9fa0f77221ff59\94800d5d-5240-419d-92ea-d79cd324eab9\scratchpad\local_copy.db (read-only)
[migrate] target : postgresql+psycopg://pubg:***@127.0.0.1:55432/mig_plain
[migrate] anonymize=no truncate=False batch=2000
[migrate] ads                read        0
[migrate] channels           read        0
[migrate] checkpoints        read        8
[migrate] deal_feedback      read        0
[migrate] market_stats       read        0
[migrate] parsed_accounts    read   56,006
[migrate] raw_messages       read   56,006
[migrate] user_alert_rules   read        0
[migrate] users              read        0
[migrate] credit_ledger      read        0
[migrate] payments           read        0
[migrate] subscriptions      read        0
[migrate] usage_events       read        0
[migrate] sequences reset: ads, channels, deal_feedback, market_stats, parsed_accounts, user_alert_rules, users, credit_ledger, payments, subscriptions, usage_events
[migrate] copy time: 11.1s

[verify] table               sqlite   postgres  status
[verify] ads                       0          0  OK
[verify] channels                  0          0  OK
[verify] checkpoints               8          8  OK
[verify] deal_feedback             0          0  OK
[verify] market_stats              0          0  OK
[verify] parsed_accounts      56,006     56,006  OK
[verify] raw_messages         56,006     56,006  OK
[verify] user_alert_rules          0          0  OK
[verify] users                     0          0  OK
[verify] credit_ledger             0          0  OK
[verify] payments                  0          0  OK
[verify] subscriptions             0          0  OK
[verify] usage_events              0          0  OK

[verify] spot checks (min/max/sum of key columns)
[verify] checkpoints.last_scraped_message_id.min: sqlite=1222 postgres=1222 OK
[verify] checkpoints.last_scraped_message_id.max: sqlite=45873 postgres=45873 OK
[verify] checkpoints.last_scraped_message_id.sum: sqlite=151362.0 postgres=151362.0 OK
[verify] parsed_accounts.id.min: sqlite=1 postgres=1 OK
[verify] parsed_accounts.id.max: sqlite=56006 postgres=56006 OK
[verify] parsed_accounts.message_id.min: sqlite=131 postgres=131 OK
[verify] parsed_accounts.message_id.max: sqlite=45873 postgres=45873 OK
[verify] parsed_accounts.message_id.sum: sqlite=1271102416.0 postgres=1271102416.0 OK
[verify] parsed_accounts.price_egp.min: sqlite=0.0 postgres=0.0 OK
[verify] parsed_accounts.price_egp.max: sqlite=145000000.0 postgres=145000000.0 OK
[verify] parsed_accounts.price_egp.sum: sqlite=26580383469.5 postgres=26580383469.5 OK
[verify] raw_messages.message_id.min: sqlite=131 postgres=131 OK
[verify] raw_messages.message_id.max: sqlite=45873 postgres=45873 OK
[verify] raw_messages.message_id.sum: sqlite=1271102416.0 postgres=1271102416.0 OK
[verify] raw_messages.date.min: sqlite=2024-12-31T22:27:28+00:00 postgres=2024-12-31T22:27:28+00:00 OK
[verify] raw_messages.date.max: sqlite=2026-05-23T21:16:46+00:00 postgres=2026-05-23T21:16:46+00:00 OK

[migrate] RESULT: PASS

real	0m12.789s
user	0m0.000s
sys	0m0.015s
```

## Output: run 2 (same target again: idempotent, no duplicates)

```text
[migrate] source : C:\Users\n\AppData\Local\Temp\claude\ae9fa0f77221ff59\94800d5d-5240-419d-92ea-d79cd324eab9\scratchpad\local_copy.db (read-only)
[migrate] target : postgresql+psycopg://pubg:***@127.0.0.1:55432/mig_plain
[migrate] anonymize=no truncate=False batch=2000
[migrate] ads                read        0
[migrate] channels           read        0
[migrate] checkpoints        read        8
[migrate] deal_feedback      read        0
[migrate] market_stats       read        0
[migrate] parsed_accounts    read   56,006
[migrate] raw_messages       read   56,006
[migrate] user_alert_rules   read        0
[migrate] users              read        0
[migrate] credit_ledger      read        0
[migrate] payments           read        0
[migrate] subscriptions      read        0
[migrate] usage_events       read        0
[migrate] sequences reset: ads, channels, deal_feedback, market_stats, parsed_accounts, user_alert_rules, users, credit_ledger, payments, subscriptions, usage_events
[migrate] copy time: 10.1s

[verify] table               sqlite   postgres  status
[verify] ads                       0          0  OK
[verify] channels                  0          0  OK
[verify] checkpoints               8          8  OK
[verify] deal_feedback             0          0  OK
[verify] market_stats              0          0  OK
[verify] parsed_accounts      56,006     56,006  OK
[verify] raw_messages         56,006     56,006  OK
[verify] user_alert_rules          0          0  OK
[verify] users                     0          0  OK
[verify] credit_ledger             0          0  OK
[verify] payments                  0          0  OK
[verify] subscriptions             0          0  OK
[verify] usage_events              0          0  OK

[verify] spot checks (min/max/sum of key columns)
[verify] checkpoints.last_scraped_message_id.min: sqlite=1222 postgres=1222 OK
[verify] checkpoints.last_scraped_message_id.max: sqlite=45873 postgres=45873 OK
[verify] checkpoints.last_scraped_message_id.sum: sqlite=151362.0 postgres=151362.0 OK
[verify] parsed_accounts.id.min: sqlite=1 postgres=1 OK
[verify] parsed_accounts.id.max: sqlite=56006 postgres=56006 OK
[verify] parsed_accounts.message_id.min: sqlite=131 postgres=131 OK
[verify] parsed_accounts.message_id.max: sqlite=45873 postgres=45873 OK
[verify] parsed_accounts.message_id.sum: sqlite=1271102416.0 postgres=1271102416.0 OK
[verify] parsed_accounts.price_egp.min: sqlite=0.0 postgres=0.0 OK
[verify] parsed_accounts.price_egp.max: sqlite=145000000.0 postgres=145000000.0 OK
[verify] parsed_accounts.price_egp.sum: sqlite=26580383469.5 postgres=26580383469.5 OK
[verify] raw_messages.message_id.min: sqlite=131 postgres=131 OK
[verify] raw_messages.message_id.max: sqlite=45873 postgres=45873 OK
[verify] raw_messages.message_id.sum: sqlite=1271102416.0 postgres=1271102416.0 OK
[verify] raw_messages.date.min: sqlite=2024-12-31T22:27:28+00:00 postgres=2024-12-31T22:27:28+00:00 OK
[verify] raw_messages.date.max: sqlite=2026-05-23T21:16:46+00:00 postgres=2026-05-23T21:16:46+00:00 OK

[migrate] RESULT: PASS
```

## Output: anonymized copy (values never printed)

```text
[migrate] source : C:\Users\n\AppData\Local\Temp\claude\ae9fa0f77221ff59\94800d5d-5240-419d-92ea-d79cd324eab9\scratchpad\local_copy.db (read-only)
[migrate] target : postgresql+psycopg://pubg:***@127.0.0.1:55432/mig_anon
[migrate] anonymize=yes truncate=True batch=2000
[migrate] target tables truncated
[migrate] ads                read        0
[migrate] channels           read        0
[migrate] checkpoints        read        8
[migrate] deal_feedback      read        0
[migrate] market_stats       read        0
[migrate] parsed_accounts    read   56,006
[migrate] raw_messages       read   56,006
[migrate] user_alert_rules   read        0
[migrate] users              read        0
[migrate] credit_ledger      read        0
[migrate] payments           read        0
[migrate] subscriptions      read        0
[migrate] usage_events       read        0
[migrate] sequences reset: ads, channels, deal_feedback, market_stats, parsed_accounts, user_alert_rules, users, credit_ledger, payments, subscriptions, usage_events
[migrate] copy time: 25.0s

[verify] table               sqlite   postgres  status
[verify] ads                       0          0  OK
[verify] channels                  0          0  OK
[verify] checkpoints               8          8  OK
[verify] deal_feedback             0          0  OK
[verify] market_stats              0          0  OK
[verify] parsed_accounts      56,006     56,006  OK
[verify] raw_messages         56,006     56,006  OK
[verify] user_alert_rules          0          0  OK
[verify] users                     0          0  OK
[verify] credit_ledger             0          0  OK
[verify] payments                  0          0  OK
[verify] subscriptions             0          0  OK
[verify] usage_events              0          0  OK

[verify] spot checks (min/max/sum of key columns)
[verify] checkpoints.last_scraped_message_id.min: sqlite=1222 postgres=1222 OK
[verify] checkpoints.last_scraped_message_id.max: sqlite=45873 postgres=45873 OK
[verify] checkpoints.last_scraped_message_id.sum: sqlite=151362.0 postgres=151362.0 OK
[verify] parsed_accounts.id.min: sqlite=1 postgres=1 OK
[verify] parsed_accounts.id.max: sqlite=56006 postgres=56006 OK
[verify] parsed_accounts.message_id.min: sqlite=131 postgres=131 OK
[verify] parsed_accounts.message_id.max: sqlite=45873 postgres=45873 OK
[verify] parsed_accounts.message_id.sum: sqlite=1271102416.0 postgres=1271102416.0 OK
[verify] parsed_accounts.price_egp.min: sqlite=0.0 postgres=0.0 OK
[verify] parsed_accounts.price_egp.max: sqlite=145000000.0 postgres=145000000.0 OK
[verify] parsed_accounts.price_egp.sum: sqlite=26580383469.5 postgres=26580383469.5 OK
[verify] raw_messages.message_id.min: sqlite=131 postgres=131 OK
[verify] raw_messages.message_id.max: sqlite=45873 postgres=45873 OK
[verify] raw_messages.message_id.sum: sqlite=1271102416.0 postgres=1271102416.0 OK
[verify] raw_messages.date.min: sqlite=2024-12-31T22:27:28+00:00 postgres=2024-12-31T22:27:28+00:00 OK
[verify] raw_messages.date.max: sqlite=2026-05-23T21:16:46+00:00 postgres=2026-05-23T21:16:46+00:00 OK

[anonymize] rows changed per pattern (values not shown):
[anonymize]   tme_invite  8
[anonymize]   tme_private 7
[anonymize]   tme_link    2,834
[anonymize]   wa_link     8
[anonymize]   at_handle   41,319
[anonymize]   phone       8
[anonymize]   user_fields 0

[migrate] RESULT: PASS
```

## Output: leftover raw identifiers in the anonymized copy (raw_handles | raw_tme | raw_wa)

```text
0|0|0
```

## Notes

- The first anonymized run left 5 rows with a raw `@handle` (handle glued to an Arabic word) and 7 rows with
  `t.me/c/<id>/<msg>` private links. Both patterns were fixed in commit `c3f82c8` with unit tests, and the
  run above is the re-run after the fix.
- Throwaway container and password were local only; the password is shown as `<pw>`/`***`.

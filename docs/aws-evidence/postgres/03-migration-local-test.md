# 03 — Migration script tested locally (two tables of 56,006 rows each)

- **Date:** 2026-12-04 13:39–13:41 UTC (re-run with the final script, commit 957c93e)
- **Run from:** operator laptop, throwaway postgres:16.16-bookworm container on 127.0.0.1:55432
- **Evidence type:** measured (real command output, copied unedited except masking)
- **Result:** PASS — counts and spot checks match; re-run inserts 0 and finds every row identical; anonymized copy has 0 raw handles, links or phone numbers

## Commands

```bash
python -c "sqlite3 backup API: data/raw/sqlite/pubg_accounts.db -> <scratch>/local_copy.db"
python scripts/migrate_sqlite_to_postgres.py --source <scratch>/local_copy.db --target postgresql+psycopg://pubg:***@127.0.0.1:55432/mig_plain
python scripts/migrate_sqlite_to_postgres.py --source <scratch>/local_copy.db --target .../mig_plain        # run 2: idempotency
ANON_SALT=<random> python scripts/migrate_sqlite_to_postgres.py --source <scratch>/local_copy.db --target .../mig_anon --anonymize
psql (mig_anon): count rows that still contain a raw @handle, t.me link, wa.me link or phone number
```

## Output: run 1 (plain copy into an empty database)

```text
### Fri Dec  4 13:39:28 UTC 2026 run 1: plain copy into empty mig_plain
sed: -e expression #1, char 8: unterminated `s' command
[migrate] source : <scratch>\local_copy.db (read-only)
[migrate] target : postgresql+psycopg://pubg:***@127.0.0.1:55432/mig_plain
[migrate] anonymize=no truncate=False batch=2000
[migrate] ads                read        0  inserted        0  already-identical        0  conflicting      0
[migrate] channels           read        0  inserted        0  already-identical        0  conflicting      0
[migrate] checkpoints        read        8  inserted        8  already-identical        0  conflicting      0
[migrate] deal_feedback      read        0  inserted        0  already-identical        0  conflicting      0
[migrate] market_stats       read        0  inserted        0  already-identical        0  conflicting      0
[migrate] parsed_accounts    read   56,006  inserted   56,006  already-identical        0  conflicting      0
[migrate] raw_messages       read   56,006  inserted   56,006  already-identical        0  conflicting      0
[migrate] user_alert_rules   read        0  inserted        0  already-identical        0  conflicting      0
[migrate] users              read        0  inserted        0  already-identical        0  conflicting      0
[migrate] credit_ledger      read        0  inserted        0  already-identical        0  conflicting      0
[migrate] payments           read        0  inserted        0  already-identical        0  conflicting      0
[migrate] subscriptions      read        0  inserted        0  already-identical        0  conflicting      0
[migrate] usage_events       read        0  inserted        0  already-identical        0  conflicting      0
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

real	0m12.724s
user	0m0.061s
sys	0m0.076s
```

## Output: run 2 (same target again: every row already identical, nothing inserted)

```text
### Fri Dec  4 13:39:41 UTC 2026 run 2: same command again (idempotency)
sed: -e expression #1, char 8: unterminated `s' command
[migrate] source : <scratch>\local_copy.db (read-only)
[migrate] target : postgresql+psycopg://pubg:***@127.0.0.1:55432/mig_plain
[migrate] anonymize=no truncate=False batch=2000
[migrate] ads                read        0  inserted        0  already-identical        0  conflicting      0
[migrate] channels           read        0  inserted        0  already-identical        0  conflicting      0
[migrate] checkpoints        read        8  inserted        0  already-identical        8  conflicting      0
[migrate] deal_feedback      read        0  inserted        0  already-identical        0  conflicting      0
[migrate] market_stats       read        0  inserted        0  already-identical        0  conflicting      0
[migrate] parsed_accounts    read   56,006  inserted        0  already-identical   56,006  conflicting      0
[migrate] raw_messages       read   56,006  inserted        0  already-identical   56,006  conflicting      0
[migrate] user_alert_rules   read        0  inserted        0  already-identical        0  conflicting      0
[migrate] users              read        0  inserted        0  already-identical        0  conflicting      0
[migrate] credit_ledger      read        0  inserted        0  already-identical        0  conflicting      0
[migrate] payments           read        0  inserted        0  already-identical        0  conflicting      0
[migrate] subscriptions      read        0  inserted        0  already-identical        0  conflicting      0
[migrate] usage_events       read        0  inserted        0  already-identical        0  conflicting      0
[migrate] sequences reset: ads, channels, deal_feedback, market_stats, parsed_accounts, user_alert_rules, users, credit_ledger, payments, subscriptions, usage_events
[migrate] copy time: 19.6s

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
### Fri Dec  4 13:40:02 UTC 2026 anonymized copy into empty mig_anon
sed: -e expression #1, char 8: unterminated `s' command
[migrate] source : <scratch>\local_copy.db (read-only)
[migrate] target : postgresql+psycopg://pubg:***@127.0.0.1:55432/mig_anon
[migrate] anonymize=yes truncate=False batch=2000
[migrate] ads                read        0  inserted        0  already-identical        0  conflicting      0
[migrate] channels           read        0  inserted        0  already-identical        0  conflicting      0
[migrate] checkpoints        read        8  inserted        8  already-identical        0  conflicting      0
[migrate] deal_feedback      read        0  inserted        0  already-identical        0  conflicting      0
[migrate] market_stats       read        0  inserted        0  already-identical        0  conflicting      0
[migrate] parsed_accounts    read   56,006  inserted   56,006  already-identical        0  conflicting      0
[migrate] raw_messages       read   56,006  inserted   56,006  already-identical        0  conflicting      0
[migrate] user_alert_rules   read        0  inserted        0  already-identical        0  conflicting      0
[migrate] users              read        0  inserted        0  already-identical        0  conflicting      0
[migrate] credit_ledger      read        0  inserted        0  already-identical        0  conflicting      0
[migrate] payments           read        0  inserted        0  already-identical        0  conflicting      0
[migrate] subscriptions      read        0  inserted        0  already-identical        0  conflicting      0
[migrate] usage_events       read        0  inserted        0  already-identical        0  conflicting      0
[migrate] sequences reset: ads, channels, deal_feedback, market_stats, parsed_accounts, user_alert_rules, users, credit_ledger, payments, subscriptions, usage_events
[migrate] copy time: 21.2s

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
[anonymize]   phone       7
[anonymize]   user_fields 0

[migrate] RESULT: PASS
```

## Output: leftover identifiers in the anonymized copy (query and result)

```text
### Fri Dec  4 13:40:39 UTC 2026 leftover identifiers in the anonymized copy (mig_anon.raw_messages, 56,006 rows)
### query:
select count(*) filter (where text ~ '@[A-Za-z][A-Za-z0-9_]{3,31}' and text !~ '@user_[0-9a-f]{10}') as raw_handles, count(*) filter (where text ~* '(t|telegram)\.me/' and text !~* '(t|telegram)\.me/(user_|\+invite_|c/private_)' and text !~* 't\.me/(user_|\+invite_|c/private_)') as raw_tme, count(*) filter (where text ~* 'wa\.me/' and text !~* 'wa\.me/anon_') as raw_wa, count(*) filter (where translate(text,'٠١٢٣٤٥٦٧٨٩','0123456789') ~ '(^|[^0-9])(\+|00)?(20)?[ -]?0?1[0125][ -]?[0-9]{3,4}[ -]?[0-9]{4}([^0-9]|$)') as phone_like_broad, count(*) filter (where translate(text,'٠١٢٣٤٥٦٧٨٩','0123456789') ~ '(^|[^0-9])((\+|00)20[ -]?0?|0)1[0125][ -]?[0-9]{3,4}[ -]?[0-9]{4}([^0-9]|$)') as phone_strict from raw_messages
 raw_handles | raw_tme | raw_wa | phone_like_broad | phone_strict 
-------------+---------+--------+------------------+--------------
           0 |       0 |      0 |                1 |            0
(1 row)

### masked shape of broad phone-like matches (digits->9, letters->a)
9 ميثك_999999999 شعبيه
```

## Notes

- **Data used:** a copy of the development dataset of **real scraped Telegram listings**, loaded only into a
  local throwaway container on the laptop; only counts and aggregates are published here, no values. The
  production database on EC2 held no scraped rows. Whether a synthetic re-run is wanted for the submission is
  the owner's decision (course §11: synthetic/test data only).
- `phone_like_broad = 1`: one row keeps a 9-digit number glued to an Arabic word with `_` and no leading 0
  (masked shape `9 ميثك_999999999`); it looks like an item id, not a phone, and is left as is.
- `channel_username` is copied unchanged: the 8 values are names of public market channels, not people.
- Earlier runs (12:32–12:46 UTC) found two anonymizer gaps (handles glued to Arabic text, `t.me/c/` links,
  fixed in `c3f82c8`) and the senior review found price numbers taken for phones (fixed in `957c93e`).
- Local paths are shown as `<scratch>`; the throwaway password as `<pw>`/`***`.

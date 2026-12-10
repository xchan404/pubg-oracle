# Fix: `/market/summary` and `/market/channels/trust` returned HTTP 500

**Evidence type:** measured. **Fix commit:** `a08f822` (branch `final-gaps`). **Regression test:** [`tests/test_market_no_dataset.py`](../../tests/test_market_no_dataset.py).

## Request and response before the fix (live, 2026-12-10 11:18 UTC, EC2 running `main` @ `1949915`)

```text
$ curl -s -w " HTTP %{http_code}" https://pubgoracle.duckdns.org/market/summary
Internal Server Error HTTP 500
$ curl -s -w " HTTP %{http_code}" https://pubgoracle.duckdns.org/market/channels/trust
Internal Server Error HTTP 500
$ for p in market/prices market/items market/reposts market/item-index; do curl -s -o /dev/null -w "%{http_code}" ...; done
market/prices 500 / market/items 500 / market/reposts 500 / market/item-index 500

# api log on EC2 (application frames of the traceback)
File "/app/api/main.py", line 260, in get_market_summary
File "/app/intelligence/trends.py", line 68, in get_market_summary
    data = self.df
File "/app/intelligence/trends.py", line 63, in df
    self._df = pd.read_csv(self.csv_path, low_memory=False)

$ docker exec pubg-oracle-api-1 ls -la /app/data /app/data/parsed
ls: cannot access '/app/data/parsed': No such file or directory
/app/data: .persistence_marker  raw/
```

**Root cause (one sentence):** every `/market/*` analytics endpoint reads `data/parsed/csv/all_parsed_accounts.csv`, which the deployed container does not have (`data/` is excluded from the image and the EBS data folder only holds `raw/`), and the resulting `FileNotFoundError` was not handled, so FastAPI answered 500.

## Regression test: fails before, passes after

```text
# before the fix (test reproduces the EC2 state: CSV path points to a missing file)
>       assert r.status_code == 200, r.text
>       assert r.status_code == 200, r.text
>       assert r.status_code == 503, r.text
>       assert r.status_code == 503, r.text
>       assert r.status_code == 503, r.text
>       assert r.status_code == 503, r.text
FAILED tests/test_market_no_dataset.py::test_market_summary_without_dataset_is_not_500
FAILED tests/test_market_no_dataset.py::test_channel_trust_without_dataset_is_not_500
FAILED tests/test_market_no_dataset.py::test_other_market_endpoints_without_dataset_say_503_not_500[/market/prices]
FAILED tests/test_market_no_dataset.py::test_other_market_endpoints_without_dataset_say_503_not_500[/market/items]
FAILED tests/test_market_no_dataset.py::test_other_market_endpoints_without_dataset_say_503_not_500[/market/reposts]
FAILED tests/test_market_no_dataset.py::test_other_market_endpoints_without_dataset_say_503_not_500[/market/item-index]
6 failed in 24.91s
      6 E       AssertionError: Internal Server Error
      2 E       assert 500 == 200
      4 E       assert 500 == 503

# after the fix
6 passed in 9.68s
[market_data] enriched dataset: 56,006 dated listings (dropped 11 without timestamps)
/market/channels/trust 200 dataset_available= True channels= 8
/market/summary 200 {'dataset_available': True, 'total_listings': 56017, 'priced_listings': 33177, 'channels_count': 9}
```

The last two lines show the normal path still works with the real local dataset (56,017 listings).

## The fix

- `intelligence/market_data.py`: `DatasetUnavailable(FileNotFoundError)` raised when the CSV is absent.
- `intelligence/trends.py`: `get_market_summary()` returns 200 with zeros/nulls and `dataset_available: false` when there is no CSV (and no division by zero on an empty file); the missing file is not cached, so uploading the CSV later works without a restart.
- `api/main.py`: `/market/channels/trust` returns `{"channels": [], "dataset_available": false}`; one exception handler turns `DatasetUnavailable` into **503** with a JSON message for the other `/market/*` endpoints.

## Response after the fix (the built `final-gaps` image, run locally with no CSV inside, 2026-12-10 12:19 UTC)

```text
### Thu Dec 10 12:19:45 UTC 2026 image pubg-oracle-api:after3 (final-gaps code), local container, no data/parsed CSV inside (same as EC2)
GET /market/summary -> 200 {"dataset_available":false,"total_listings":0,"priced_listings":0,"price_detection_rate":null,"avg_price_egp":null,"median_price_egp":null,"min_price_egp":null,"max_price_egp":null,"channels_count":0,"channels":{}}

GET /market/channels/trust -> 200 {"channels":[],"dataset_available":false,"method":"no parsed dataset loaded on this deployment"}

GET /market/prices -> 503 {"detail":"Market dataset is not loaded on this deployment.","dataset_available":false}
GET /market/items -> 503 {"detail":"Market dataset is not loaded on this deployment.","dataset_available":false}
GET /market/reposts -> 503 {"detail":"Market dataset is not loaded on this deployment.","dataset_available":false}
GET /market/item-index -> 503 {"detail":"Market dataset is not loaded on this deployment.","dataset_available":false}
POST /evaluate (no credentials) -> 401 {"detail":"Sign in to evaluate: open the dashboard from the Telegram bot."}

POST /evaluate X-Internal-Token: wrong -> 401
GET /media/backups/postgres/x.dump -> 403 {"detail":"Only media/ objects can be shared."}

GET /media/exports/all_parsed_accounts.csv -> 403 {"detail":"Only media/ objects can be shared."}

container user: appuser
### Thu Dec 10 12:20:12 UTC 2026 re-run of the authorised call (output parsed correctly)
POST /evaluate X-Internal-Token: <correct> -> 200 {'fair_value_egp': 8000.0, 'deal_verdict': 'OVERPRICED', 'price_range': '2654 - 13346 EGP'}
POST /evaluate X-Admin-Token: <correct> -> 200
```

**Live verification on EC2: NOT DONE yet** — deploying the new image needs a rebuild on the instance (stops the app containers for about 10 minutes); it was not run without the owner's go-ahead.

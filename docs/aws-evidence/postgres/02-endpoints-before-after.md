# PART 3 — DB-backed endpoints before and after the migration

- **Date:** before: 2026-12-04 12:27 UTC (SQLite); after: 2026-12-04 12:54 UTC (PostgreSQL)
- **Run from:** operator laptop (public internet, through Caddy on 443)
- **Evidence type:** measured (real command output, copied unedited except masking)
- **Result:** PASS — every response is byte-identical before and after

## Commands

```bash
# the DuckDNS A record still pointed at the old IP 3.88.249.194, so --resolve pins the domain to the
# instance's current IP 44.205.251.244 (TLS certificate for pubgoracle.duckdns.org still valid)
for p in healthz health health/data deals/recent market/summary portfolio/summary market/channels/trust; do
  curl -s -m 30 --resolve pubgoracle.duckdns.org:443:44.205.251.244 -o before_$p.json -w '%{http_code}' https://pubgoracle.duckdns.org/$p
done
# same loop after the migration into after_$p.json, then: cmp before_$p.json after_$p.json
```

## Output: comparison

```text
/healthz 200 IDENTICAL
/health 200 IDENTICAL
/health/data 200 IDENTICAL
/deals/recent 200 IDENTICAL
/market/summary 500 IDENTICAL
/portfolio/summary 200 IDENTICAL
/market/channels/trust 500 IDENTICAL
```

## Output: response bodies (after; byte-identical to before)

```text
healthz: {"status":"ok"}
health: {"status":"ok","model_loaded":true,"data":{"status":"empty","is_stale":true,"last_listing_at":null,"hours_since_last":null,"listings_total":0,"listings_24h":0,"listings_7d":0,"channels_24h":0,"stale_after_hours":24.0}}
health_data: {"status":"empty","is_stale":true,"last_listing_at":null,"hours_since_last":null,"listings_total":0,"listings_24h":0,"listings_7d":0,"channels_24h":0,"stale_after_hours":24.0}
deals_recent: {"deals":[]}
market_summary: Internal Server Error
portfolio_summary: {"positions":[],"totals":{"positions_total":0,"open_positions":0,"closed_positions":0,"realized_pnl_egp":0,"avg_roi_pct_closed":null,"win_rate_pct":null,"capital_in_open_positions_egp":0,"total_cost_basis_egp":0}}
market_channels_trust: Internal Server Error
```

## Output: POST /mcp without a token (after)

```text
POST /mcp no token -> 401
```

## Notes

- `/market/summary` and `/market/channels/trust` returned `500` **before** the migration too. They read the
  CSV dataset (`data/parsed/csv/all_parsed_accounts.csv`), which is not present on the instance; this is not
  caused by the database change and is listed as an open point.
- The database was empty before and after, so these endpoints show empty results; the comparison proves the
  API serves the same answers from PostgreSQL, not that data was moved (no data existed).

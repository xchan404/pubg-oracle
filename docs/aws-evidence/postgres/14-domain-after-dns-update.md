# 14 — Domain works again after the DuckDNS update

- **Date:** 2026-12-04 16:26 +02:00 (14:26 UTC)
- **Run from:** operator laptop (allowed IP)
- **Evidence type:** measured
- **Result:** PASS — `pubgoracle.duckdns.org` resolves to the instance (`32.202.17.167`); HTTPS `/healthz` 200 and `/mcp` without token 401 through the domain, no `--resolve`; 5432 on the domain times out

```text
# Domain check after the DuckDNS update
Date: 2026-12-04 16:26:09 +02:00
Source public IP: 196.155.70.181
## Resolve-DnsName pubgoracle.duckdns.org -Server 1.1.1.1
32.202.17.167
## curl.exe -s https://pubgoracle.duckdns.org/healthz
{"status":"ok"} HTTP 200
## curl.exe -s -o NUL -w %{http_code} -X POST https://pubgoracle.duckdns.org/mcp (no token)
401
## Test-NetConnection pubgoracle.duckdns.org -Port 5432 -> TcpTestSucceeded=False elapsed_seconds=20.7
```

# 07 — MCP auth and a real write path into PostgreSQL

- **Date:** 2026-12-04 12:56 UTC
- **Run from:** EC2 over SSH, requests sent to https://pubgoracle.duckdns.org/mcp through Caddy
- **Evidence type:** measured (real command output, copied unedited except masking)
- **Result:** PASS — read token refused for writes; write lands in PostgreSQL and is deleted; revoked token gets 401

## Commands

```bash
# bash scripts/evidence/mcp_write_check.sh
# two temporary tokens (read, write) generated on the host, hashes added to MCP_TOKENS_JSON, mcp recreated;
# raw tokens never printed. Afterwards .env restored from its backup and mcp recreated (tokens revoked).
curl ... tools/call set_alert_rule (read token)       # expect Forbidden
curl ... tools/call set_alert_rule (write token)      # creates a row
psql (inside db): select ... from user_alert_rules
curl ... tools/call delete_alert_rule (write token)
curl ... tools/list (revoked write token)            # expect 401
```

## Output

```text
temporary tokens added: 7 records total
== read token -> set_alert_rule (expect Forbidden) ==
data: {"jsonrpc":"2.0","id":3,"result":{"content":[{"text":"Error executing tool set_alert_rule: Forbidden: user 'pg-verify-reader' has role 'read'; 'write' role required","type":"text"}],"isError":true}}
== Postgres user_alert_rules before write ==
0
== write token -> set_alert_rule ==
data: {"jsonrpc":"2.0","id":4,"result":{"content":[{"text":"{\n  \"status\": \"created\",\n  \"rule\": {\n    \"id\": 1,\n    \"user_id\": \"pg-verify-writer\",\n    \"name\": \"pg-verify-rule\",\n    \"item_keyword\": \"m416\",\n    \"max_price_egp\": 7500.0,\n    \"min_profit_egp\": 0.0,\n    \"enabled\": true,\n    \"created_at\": \"2026-12-04T12:56:37.173810\",\n    \"updated_at\": \"2026-12-04T12:56:37.173810\"\n  }\n}","type":"text"}],"isError":false,"structuredContent":{"status":"created","rule":{"id":1,"user_id":"pg-verify-writer","name":"pg-verify-rule","item_keyword":"m416","max_price_egp":7500.0,"min_profit_egp":0.0,"enabled":true,"created_at":"2026-12-04T12:56:37.173810","updated_at":"2026-12-04T12:56:37.173810"}}}}
== Postgres row written (queried inside db container) ==
1|pg-verify-writer|pg-verify-rule|7500|m416|t
== write token -> delete_alert_rule id=1 ==
data: {"jsonrpc":"2.0","id":5,"result":{"content":[{"text":"{\n  \"status\": \"deleted\",\n  \"rule_id\": 1\n}","type":"text"}],"isError":false,"structuredContent":{"status":"deleted","rule_id":1}}}
== Postgres user_alert_rules after delete ==
0
== temporary tokens revoked; write token now -> HTTP status ==
401
-rw-------. 1 ec2-user ec2-user 3031 Dec  4 12:35 .env
```

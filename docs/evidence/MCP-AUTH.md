# MCP Authentication & Authorization Evidence

**Status:** **DONE** (2026-11-30)
**Goal:** Verify that the MCP server enforces token authentication, role-based access control, port isolation, and Caddy path blocking on the live EC2 deployment over HTTPS.
**Endpoint:** `https://pubgoracle.duckdns.org/mcp` (`3.88.249.194`)

## Checks

| # | Check | Command | Expected | Actual Result | Pass/Fail |
|---|-------|---------|----------|---------------|-----------|
| a | Health check | `curl -i https://pubgoracle.duckdns.org/healthz` | `HTTP/1.1 200`, `{"status":"ok"}` | `HTTP/1.1 200 OK`, `Via: 1.1 Caddy`, `{"status":"ok"}` — [healthz.txt](../aws-evidence/healthz.txt) | **PASS** |
| b | No token → 401 | `curl -i -s -X POST https://pubgoracle.duckdns.org/mcp` (no token) | `HTTP/1.1 401` | `HTTP/1.1 401 Unauthorized`, `{"error":"unauthorized","detail":"Valid Bearer token required"}` — [mcp-no-token.txt](../aws-evidence/mcp-no-token.txt) | **PASS** |
| c | Valid read token → `initialize` & `tools/list` | `curl` with `Authorization: Bearer <READ_TOKEN>` and `initialize` / `tools/list` | `HTTP/2 200` with `serverInfo` and 7 tools | Tokens created via `scripts/create_mcp_token.py` (redacted); `HTTP/2 200`, `serverInfo.name: "pubg-oracle"`, all 7 tools listed — [mcp-list-tools.txt](../aws-evidence/mcp-list-tools.txt) | **PASS** |
| d | Read token → write tool rejected | `curl` with `<READ_TOKEN>` calling `set_alert_rule` | `"isError":true`, write role required | `HTTP/2 200` SSE with `"isError":true` and `"Forbidden: user 'live-reader' has role 'read'; 'write' role required"` — [mcp-read-write-deny.txt](../aws-evidence/mcp-read-write-deny.txt) | **PASS** |
| e | Write token → set, list, delete rule | `set_alert_rule` → `list_my_alert_rules` → `delete_alert_rule` | Rule created, listed, deleted | Created rule `id=1` (`live-writer`), `list_my_alert_rules` returned `count: 1`, `delete_alert_rule` returned `"status": "deleted"` — [mcp-write-lifecycle.txt](../aws-evidence/mcp-write-lifecycle.txt) | **PASS** |
| f | Ports 8000/8001 closed from internet | `Test-NetConnection 3.88.249.194 -Port 8000/8001` & `curl -m 5` | Refused / timed out | `TcpTestSucceeded: False` on both `8000` and `8001`; `curl` timed out after `5005 ms` / `5004 ms` — [ports-closed.txt](../aws-evidence/ports-closed.txt) | **PASS** |
| g | Blocked paths → 403 | `curl -i https://pubgoracle.duckdns.org/rules`, `/user`, `/user/someone/rules`, `/internal`, `/internal/anything`, `POST /mlops/retrain` | `403` for each | Initial run returned `200`/`404` (Caddy directive ordering bug); fixed in `Caddyfile` (`handle @internal_only { respond 403 }`) and re-tested: all 6 paths return `HTTP/1.1 403 Forbidden` — [caddy-403.txt](../aws-evidence/caddy-403.txt) | **PASS** |

## Raw Evidence Files

- [security-group.txt](../aws-evidence/security-group.txt)
- [deploy.txt](../aws-evidence/deploy.txt)
- [healthz.txt](../aws-evidence/healthz.txt)
- [mcp-no-token.txt](../aws-evidence/mcp-no-token.txt)
- [mcp-list-tools.txt](../aws-evidence/mcp-list-tools.txt)
- [mcp-read-write-deny.txt](../aws-evidence/mcp-read-write-deny.txt)
- [mcp-write-lifecycle.txt](../aws-evidence/mcp-write-lifecycle.txt)
- [ports-closed.txt](../aws-evidence/ports-closed.txt)
- [caddy-403.txt](../aws-evidence/caddy-403.txt)

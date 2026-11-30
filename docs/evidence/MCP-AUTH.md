# MCP Authentication & Authorization Evidence

**Status:** **NOT YET RUN**
**Goal:** Verify that the MCP server enforces token authentication, role-based access control, port isolation, and Caddy path blocking on a live EC2 deployment with a real domain and HTTPS.
**Expected:** All checks pass as described below.
**Date/Time:** TODO(Mohamed): fill after running

> **Important:** Run all checks from your local machine (or any machine outside the EC2 instance), not from the instance itself.

## Checks

| # | Check | Command | Expected | Actual Result | Pass/Fail |
|---|-------|---------|----------|---------------|-----------|
| a | Health check | `curl -i https://<DOMAIN>/healthz` | `HTTP/2 200`, `{"status":"ok"}` | TODO(Mohamed) | TODO |
| b | No token → 401 | `curl -i -s -X POST https://<DOMAIN>/mcp -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'` | `HTTP/2 401` | TODO(Mohamed) | TODO |
| c | Valid read token → initialize / tools/list | `curl` with `Authorization: Bearer <READ_TOKEN>`, `Accept: application/json, text/event-stream`, and `initialize` / `tools/list` | `HTTP/2 200` with `serverInfo` and 7 tools | TODO(Mohamed) | TODO |
| d | Read token → write tool rejected | `curl` with read token calling `set_alert_rule` | `"isError":true`, write role required | TODO(Mohamed) | TODO |
| e | Write token → set, list, delete rule | Three `curl` calls: `set_alert_rule`, `list_my_alert_rules`, `delete_alert_rule` | Rule created, listed, deleted | TODO(Mohamed) | TODO |
| f | Ports 8000/8001 closed | `nc -zv <IP> 8000` and `nc -zv <IP> 8001` | Connection refused / timed out | TODO(Mohamed) | TODO |
| g | Blocked paths → 403 | `curl -i https://<DOMAIN>/rules`, `/user/x/rules`, `/internal/x`, `/mlops/retrain` | `HTTP/2 403` for each | TODO(Mohamed) | TODO |

## Full Command Reference

See [docs/DEPLOYMENT.md](../DEPLOYMENT.md#verification-checks) for the exact `curl` commands to copy-paste.

## Screenshots

TODO(Mohamed): list screenshot filenames here (e.g. `mcp-auth-401.png`, `mcp-auth-write-rule.png`, `ports-closed.png`, `caddy-403.png`)

## Overall Result

TODO(Mohamed): ALL PASS / PARTIAL / FAIL

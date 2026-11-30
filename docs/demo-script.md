# Bonus Demo Video Shot List — PUBG Oracle MCP & AI Agent

> **IMPORTANT PRIVACY REMINDER:** Hide or mask all Bearer tokens, `API_KEY` values, and `.env` contents before recording. Never echo raw secrets on screen—pass tokens via environment variables (`$env:PUBG_ORACLE_MCP_TOKEN` / `$PUBG_ORACLE_MCP_TOKEN`) or pre-configured client headers.

## Pre-Recording Setup (Off Camera)

1. Confirm EC2 Security Group allows **TCP 443** and **TCP 80** from `0.0.0.0/0` (and **port 8000 is closed**).
2. Confirm DNS (`A` record / DuckDNS) points `<domain>` to the current EC2 public IP.
3. On EC2, confirm `docker compose -f docker-compose.yml -f compose.aws.yaml ps` shows `api`, `mcp`, `caddy`, and `scheduler` are Up/Healthy.
4. Ensure two tokens exist (generated via `python scripts/create_mcp_token.py`):
   - A `write` token for your user (stored in `MCP_AGENT_TOKEN` / `PUBG_ORACLE_MCP_TOKEN` / Claude connector).
   - Keep a second invalid string ready for Shot 4.

---

## Shot 1 — In-App AI Agent Multi-Step Chained Task (~60s)

- **Show:** Terminal running the in-app AI agent against the live HTTPS MCP endpoint:
  ```bash
  export MCP_URL="https://<domain>/mcp"
  # MCP_AGENT_TOKEN and LLM_API_KEY already exported in shell
  python -m agent --demo
  ```
- **What must be visible on screen:**
  1. `[agent] Discovered 7 MCP tools: evaluate_listing, get_market_summary, get_item_price, list_recent_deals, list_my_alert_rules, set_alert_rule, delete_alert_rule`
  2. `[step 1/8] Tool call: evaluate_listing(...)` and `[step 1/8] Tool result [OK]: ...` (shows fair value in EGP, range, security score).
  3. `[step 2/8] Tool call: set_alert_rule(...)` and `[step 2/8] Tool result [OK]: {"status": "created", ...}`.
  4. Final assistant answer summarizing the valuation and the newly created personal alert rule.

## Shot 2 — Claude Custom Connector Using Remote MCP (~45s)

- **Show:** Claude web/desktop UI -> Settings -> Connectors -> Custom Connector already configured with:
  - URL: `https://<domain>/mcp`
  - Auth header: `Authorization: Bearer <token>` (masked/already saved, do not reveal raw token)
- **Action in chat:** Ask Claude:
  > "Check my PUBG Oracle alert rules, then evaluate this listing: 'level 75 glacier m416 max mummy asking 9500 EGP', and tell me if it matches."
- **What must be visible on screen:**
  - Claude invokes `list_my_alert_rules` and `evaluate_listing` against your remote server and displays the returned fair value, security verdict, and rule list.

## Shot 3 — Codex CLI Using Remote MCP (~45s)

- **Show:** Terminal with `~/.codex/config.toml` (only `bearer_token_env_var = "PUBG_ORACLE_MCP_TOKEN"`, no raw token in the file):
  ```bash
  cat ~/.codex/config.toml
  ```
- **Action in Codex:**
  1. Run `/mcp` inside Codex to confirm `pubg_oracle` and its 7 tools are listed.
  2. Ask Codex:
     > "Use pubg_oracle to get the market summary and list my alert rules."
- **What must be visible on screen:**
  - `/mcp` tool listing for `pubg_oracle` and tool execution output from `get_market_summary` / `list_my_alert_rules`.

## Shot 4 — Authentication Rejection (HTTP 401) (~20s)

- **Show:** Terminal running two `curl` requests against `https://<domain>/mcp`:
  1. Missing token:
     ```bash
     curl -i -s -X POST https://<domain>/mcp \
       -H "Content-Type: application/json" \
       -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'
     ```
  2. Invalid token:
     ```bash
     curl -i -s -X POST https://<domain>/mcp \
       -H "Authorization: Bearer invalid-token-demo" \
       -H "Content-Type: application/json" \
       -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'
     ```
- **What must be visible on screen:**
  - `HTTP/2 401` (or `HTTP/1.1 401 Unauthorized`) and JSON body:
    `{"error":"unauthorized","detail":"Valid Bearer token required"}`.

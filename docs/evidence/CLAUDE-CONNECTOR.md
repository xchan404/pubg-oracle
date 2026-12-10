# Claude Client Setup & Evidence (Claude Code CLI + Custom Connector)

**Status:** **PARTIAL** *(Claude Code CLI signed in & `claude mcp list` `✓ Connected` verified on live HTTPS server; prompt execution blocked by account usage limit: `You've hit your limit · resets Dec 7, 11am (Africa/Cairo)`)*  
**Primary Demo Client:** **Claude Code CLI** (`2.1.83`)  
**Alternative Path:** **Claude Web Custom Connector** (`claude.ai`)  
**Endpoint:** `https://pubgoracle.duckdns.org/mcp`

## Which Token Role to Use

- Use a **`read` token** (`role: "read"`) for normal Claude exploration and listing evaluation: it grants access to the 5 read-only tools (`evaluate_listing`, `get_market_summary`, `get_item_price`, `list_recent_deals`, `list_my_alert_rules`) while blocking `set_alert_rule` and `delete_alert_rule` on the server.
- Only use a **`write` token** (`role: "write"`) if you explicitly want Claude to create, update, or delete your personal alert rules.
- Caddy (`Caddyfile` `handle /mcp* { reverse_proxy mcp:8001 { flush_interval -1 } }`) forwards the `Authorization: Bearer <token>` header untouched to `mcp:8001`, where `mcp_server/auth.py` validates its SHA-256 hash.

---

## Primary Path — Claude Code CLI (Used in Demo)

1. Generate or locate your `read` token outside the repo (never commit it or pass it in `project` `.mcp.json` scope):
   ```powershell
   $tok = (Get-Content -Raw "$HOME\.pubgoracle\claude-read-token.txt").Trim()
   claude mcp add -s user --transport http pubgoracle https://pubgoracle.duckdns.org/mcp --header "Authorization: Bearer $tok"
   ```
   *(Flags verified via `claude mcp add --help`: `-s user` saves to `~/.claude.json` outside the repository; `--transport http` uses Streamable HTTP.)*
2. Verify connection (no secrets printed):
   ```powershell
   claude mcp list
   ```
   Expected line:
   ```text
   pubgoracle: https://pubgoracle.duckdns.org/mcp (HTTP) - ✓ Connected
   ```
3. Run a multi-step prompt using `pubgoracle` tools:
   ```powershell
   claude "Using the pubgoracle MCP tools, evaluate 'level 75 glacier m416 max mummy asking 9500 EGP', list recent deals, check my alert rules, and look up glacier_m416 price."
   ```

### Actual Claude Code Result (2026-12-05)

- **Registration & `claude mcp list`:** **DONE** — `pubgoracle: https://pubgoracle.duckdns.org/mcp (HTTP) - ✓ Connected`, captured in [`screenshots/claude-01-mcp-list.png`](../../screenshots/claude-01-mcp-list.png) (`1920x1080`).
- **MCP Tool Discovery (`init`):** Claude Code `stream-json` `init` enumerated all 7 tools (`mcp__pubgoracle__evaluate_listing`, `mcp__pubgoracle__get_market_summary`, `mcp__pubgoracle__get_item_price`, `mcp__pubgoracle__list_recent_deals`, `mcp__pubgoracle__list_my_alert_rules`, `mcp__pubgoracle__set_alert_rule`, `mcp__pubgoracle__delete_alert_rule`).
- **Prompt Execution (`claude-02-tool-call.png`, `claude-03-answer.png`):** **NOT DONE** — Authentication succeeded, but Anthropic returned the account usage quota error `You've hit your limit · resets Dec 7, 11am (Africa/Cairo)` on both default and `--model haiku` runs. Needs quota reset or an `ANTHROPIC_API_KEY`.

---

## Alternative Path — `claude.ai` Custom Connector (Web UI)

1. Open Claude (`https://claude.ai`) → **Customize → Connectors → "+ Add" → "Add custom connector"**.
2. Paste URL: `https://pubgoracle.duckdns.org/mcp` → click **Continue**.
3. Under **Sign-in method**, choose **"API key"**.
4. Paste your **read** token (generated on EC2 via `python3 scripts/create_mcp_token.py --user claude --role read --env-only`).
5. Set **"Send as"** to **"Authorization: Bearer"** → click **Add**.
6. Note: Automated capture of this path stopped at `https://claude.ai/settings/connectors?attempt=0` due to Cloudflare security verification and locked live Edge cookies.

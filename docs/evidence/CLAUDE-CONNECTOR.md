# Claude Client Setup & Evidence (Claude Code CLI + Custom Connector)

**Status:** **DONE** *(Claude Code CLI signed in, `claude mcp list` `✓ Connected` verified, and Beat 7 tool calls + final answer captured on live HTTPS server at `https://pubgoracle.duckdns.org/mcp`; `claude.ai` custom connector connected and recorded on 2026-12-18)*  
**Primary Demo Client:** **Claude Code CLI** (`2.1.83`)  
**Alternative Path:** **Claude Web Custom Connector** (`claude.ai`)  
**Endpoint:** `https://pubgoracle.duckdns.org/mcp`

## Claude app connector check (2026-12-10 12:41 UTC)

From a Claude app session with the PUBG Oracle connector enabled (same server, `https://pubgoracle.duckdns.org/mcp`), two tools were called live after the final-gap deploy: `evaluate_listing(text="level 77 glacier m416 max mummy mclaren", asking_price=18500)` → `fair_value_egp 8000`, `OVERPRICED`, range `2654 - 13346 EGP`; `get_market_summary()` → `dataset_available: false`, `total_listings 0`. Recorded in [gap1-market-500.md](gap1-market-500.md#live-verification-on-ec2-after-the-deploy-2026-12-10-1240-1241-utc-final-gaps-ad7df10). The connector page and a tool call were captured on 2026-12-18; see [Actual `claude.ai` Custom Connector Result](#actual-claudeai-custom-connector-result-2026-12-18).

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

### Actual Claude Code Result (2026-12-05 & 2026-12-10)

- **Registration & `claude mcp list`:** **DONE** — `pubgoracle: https://pubgoracle.duckdns.org/mcp (HTTP) - ✓ Connected`, captured in [`screenshots/claude-01-mcp-list.png`](../../screenshots/claude-01-mcp-list.png) (`1920x1080`).
- **MCP Tool Discovery (`init`):** Claude Code `stream-json` `init` enumerated all 7 tools (`mcp__pubgoracle__evaluate_listing`, `mcp__pubgoracle__get_market_summary`, `mcp__pubgoracle__get_item_price`, `mcp__pubgoracle__list_recent_deals`, `mcp__pubgoracle__list_my_alert_rules`, `mcp__pubgoracle__set_alert_rule`, `mcp__pubgoracle__delete_alert_rule`).
- **Live MCP Tool Calls & Final Answer (`claude-02-tool-call.png`, `claude-03-answer.png`):** **DONE** (after quota reset, **2026-12-10**) — Executed `claude -p --allowedTools "mcp__pubgoracle__*" --tools "" --no-session-persistence --output-format stream-json --verbose` (`claude-sonnet-4-6`) against `https://pubgoracle.duckdns.org/mcp`. Claude invoked `pubgoracle/list_my_alert_rules`, `pubgoracle/list_recent_deals`, and `pubgoracle/evaluate_listing` (`5,380 EGP` fair value vs `9,500 EGP` ask, `OVERPRICED`, trust `50/100`), captured mid-execution in [`screenshots/claude-02-tool-call.png`](../../screenshots/claude-02-tool-call.png) (`1920x1080`), on completion in [`screenshots/claude-03-answer.png`](../../screenshots/claude-03-answer.png) (`1920x1080`), and in Beat 7 of `artifacts/video/mcp-demo.mp4` (`result: success in 8.9s`).

---

## Alternative Path — `claude.ai` Custom Connector (Web UI)

1. Open Claude (`https://claude.ai`) → **Customize → Connectors → "+ Add" → "Add custom connector"**.
2. Paste URL: `https://pubgoracle.duckdns.org/mcp` → click **Continue**.
3. Under **Sign-in method**, choose **"API key"**.
4. Paste your **read** token (generated on EC2 via `python3 scripts/create_mcp_token.py --user claude --role read --env-only`).
5. Set **"Send as"** to **"Authorization: Bearer"** → click **Add**.
6. The connector page shows **Connected**; enable the connector for a chat from **+ → Plugins**.

### Actual `claude.ai` Custom Connector Result (2026-12-18)

- **Connector:** `Pubgoracle MCP`, custom connector for `https://pubgoracle.duckdns.org/mcp`, status **Connected**, read token for user `claude` (the same token Claude Code uses; not shown on screen). Captured in [`screenshots/claude-04-connector-settings.png`](../../screenshots/claude-04-connector-settings.png) (`776x1030`).
- **Prompt:** "Using the PUBG Oracle connector, evaluate 'level 75 glacier m416 max mummy asking 9500 EGP' and list my alert rules."
- **Tool calls:** `evaluate_listing(text="level 75 glacier m416 max mummy", asking_price=9500)` → `fair_value_egp 5380`, `OVERPRICED`, range `34 - 10726 EGP`, confidence `95%`, detected `glacier_m416`; `list_my_alert_rules()` → no rules. The expanded request and response are in [`screenshots/claude-05-connector-tool-call.png`](../../screenshots/claude-05-connector-tool-call.png) (`776x1030`).
- **Video:** Beat 7b of `artifacts/video/mcp-demo.mp4` (`330.88–365.21s`): connector page, the chat (waiting time shown at 4× speed, captioned), the answer, and the expanded `evaluate_listing` call.

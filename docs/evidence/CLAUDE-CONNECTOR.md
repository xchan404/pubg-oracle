# Claude Custom Connector Setup & Evidence

**Status:** **NOT DONE** *(requires Mohamed's Claude account; URL and auth header verified on server)*
**Goal:** Connect Claude to the live PUBG Oracle MCP server over HTTPS and confirm the 7 tools are discovered and callable.
**Endpoint:** `https://pubgoracle.duckdns.org/mcp`

## Which Token Role to Use

- Use a **`read` token** (`role: "read"`) for normal Claude exploration and listing evaluation: it grants access to the 5 read-only tools (`evaluate_listing`, `get_market_summary`, `get_item_price`, `list_recent_deals`, `list_my_alert_rules`) while blocking `set_alert_rule` and `delete_alert_rule` on the server.
- Only use a **`write` token** (`role: "write"`) if you explicitly want Claude to create, update, or delete your personal alert rules.
- Caddy (`Caddyfile` `handle /mcp* { reverse_proxy mcp:8001 { flush_interval -1 } }`) forwards the `Authorization: Bearer <token>` header untouched to `mcp:8001`, where `mcp_server/auth.py` validates its SHA-256 hash.

## Exact Clicks in Claude

1. Open Claude → **Customize → Connectors → "+ Add" → "Add custom connector"**.
2. Paste URL: `https://pubgoracle.duckdns.org/mcp` → click **Continue**.
3. Under **Sign-in method**, choose **"API key"**.
4. Paste your **read** token (generated on EC2 via `python3 scripts/create_mcp_token.py --user claude --role read --env-only`; use a `write` token only if you want Claude to create/delete rules).
5. Set **"Send as"** to **"Authorization: Bearer"**.
6. Click **Add**.
7. **Expected result:** All 7 PUBG Oracle tools (`evaluate_listing`, `get_market_summary`, `get_item_price`, `list_recent_deals`, `list_my_alert_rules`, `set_alert_rule`, `delete_alert_rule`) appear under the connector, and asking Claude:
   > "Use pubgoracle to get the market summary and list my alert rules."
   invokes the tools over HTTPS and displays the results.

## Actual Result

### Connector configured?

TODO(Mohamed): yes/no, screenshot filename

### Tools discovered?

TODO(Mohamed): confirm the 7 tools appear in Claude

### Chat with tool calls

TODO(Mohamed): paste or screenshot the chat showing tool invocations and results

## Date / Time

TODO(Mohamed): fill date and time

## Screenshots

TODO(Mohamed): list screenshot filenames (e.g. `claude-connector-settings.png`, `claude-tools-list.png`, `claude-chat-tools.png`)

## Pass / Fail

TODO(Mohamed): PASS or FAIL

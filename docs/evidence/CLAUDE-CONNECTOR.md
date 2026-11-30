# Claude Custom Connector Evidence

**Status:** **NOT YET RUN**
**Goal:** Connect Claude to the live PUBG Oracle MCP server via a custom connector and verify tools are discovered and usable.
**Expected:** Claude discovers 7 tools and can call `evaluate_listing` and `list_my_alert_rules` against the live server.

## Steps

1. Open Claude → **Settings → Connectors → Add custom connector**.
2. Set:
   - **Name:** `PUBG Oracle`
   - **Remote MCP server URL:** `https://pubgoracle.duckdns.org/mcp` (verified live; use `<YOUR_DOMAIN>` if domain changes)
   - **Authentication:** Fixed header / credential
   - **Header:** `Authorization` = `Bearer <token>` (use a write-role token)
3. Save the connector.
4. Verify 7 tools appear in Claude's tool list.
5. In a new chat, ask:
   > "Check my PUBG Oracle alert rules, then evaluate this listing: 'level 75 glacier m416 max mummy asking 9500 EGP', and tell me if it matches."
6. Confirm Claude calls `list_my_alert_rules` and `evaluate_listing`.
7. Take screenshots of:
   - Connector settings (with token masked)
   - Tool list showing 7 PUBG Oracle tools
   - Chat with tool calls and results visible

## Actual Result

### Connector configured?

TODO(Mohamed): yes/no, screenshot filename

### Tools discovered?

TODO(Mohamed): list what tools Claude shows

### Chat with tool calls

TODO(Mohamed): paste or screenshot the chat showing tool invocations and results

## Date / Time

TODO(Mohamed): fill date and time

## Screenshots

TODO(Mohamed): list screenshot filenames (e.g. `claude-connector-settings.png`, `claude-tools-list.png`, `claude-chat-tools.png`)

## Pass / Fail

TODO(Mohamed): PASS or FAIL

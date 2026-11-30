# Codex CLI MCP Connection Evidence

**Status:** **NOT YET RUN**
**Goal:** Connect Codex CLI to the live PUBG Oracle MCP server and verify tools are discovered and usable.
**Expected:** Codex discovers 7 tools via `/mcp` and can call `get_market_summary` and `list_my_alert_rules`.

## Steps

1. Export the MCP token in your shell:
   ```bash
   export PUBG_ORACLE_MCP_TOKEN="<your-token-here>"
   ```

2. Add to `~/.codex/config.toml`:
   ```toml
   [mcp_servers.pubg_oracle]
   url = "https://pubgoracle.duckdns.org/mcp"
   bearer_token_env_var = "PUBG_ORACLE_MCP_TOKEN"
   ```

3. Open Codex CLI and run `/mcp`.
4. Verify `pubg_oracle` appears with 7 tools listed.
5. Ask Codex:
   > "Use pubg_oracle to get the market summary and list my alert rules."
6. Confirm tool calls execute and return results.
7. Take screenshots of:
   - `config.toml` (token env var only, no raw token)
   - `/mcp` output showing `pubg_oracle` and 7 tools
   - Chat with tool calls and results

## Actual Result

### Config set up?

TODO(Mohamed): yes/no

### Tools discovered via /mcp?

TODO(Mohamed): paste the /mcp output

### Chat with tool calls

TODO(Mohamed): paste or screenshot the chat showing tool invocations and results

## Date / Time

TODO(Mohamed): fill date and time

## Screenshots

TODO(Mohamed): list screenshot filenames (e.g. `codex-mcp-list.png`, `codex-tools-call.png`)

## Pass / Fail

TODO(Mohamed): PASS or FAIL

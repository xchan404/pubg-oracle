# Codex CLI MCP Connection Setup & Evidence

**Status:** **DONE** (2026-12-05) — `codex exec -m gpt-5.6-luna` called `list_my_alert_rules`, `list_recent_deals` and `evaluate_listing` on the live server; all three `(completed)`, `fair_value_egp 5380`. Transcript: [codex-run.txt](codex-run.txt) (lines 48–53, 74); screenshots: [../../screenshots/codex-01-mcp-list.png](../../screenshots/codex-01-mcp-list.png), [codex-02-tool-call.png](../../screenshots/codex-02-tool-call.png); video beat 8 of `artifacts/video/mcp-demo.mp4`.
**Goal:** Register the live PUBG Oracle MCP server in Codex CLI using an environment-variable Bearer token and verify tool calls.
**Endpoint:** `https://pubgoracle.duckdns.org/mcp`

## Command (Verified Against Installed `codex mcp add --help`)

Export the token in your shell (never paste raw tokens into `~/.codex/config.toml`):

**Linux / macOS:**
```bash
export MCP_TOKEN="<your-mcp-token>"
codex mcp add pubgoracle --url https://pubgoracle.duckdns.org/mcp --bearer-token-env-var MCP_TOKEN
```

**Windows PowerShell:**
```powershell
$env:MCP_TOKEN = "<your-mcp-token>"
codex mcp add pubgoracle --url https://pubgoracle.duckdns.org/mcp --bearer-token-env-var MCP_TOKEN
```

*(Checked with `codex mcp add --help`: `--url <URL>` registers a Streamable HTTP server and `--bearer-token-env-var <ENV_VAR>` reads the Bearer token from `MCP_TOKEN`.)*

## Resulting `~/.codex/config.toml` Snippet

```toml
[mcp_servers.pubgoracle]
url = "https://pubgoracle.duckdns.org/mcp"
bearer_token_env_var = "MCP_TOKEN"
```

Use a **`read`** token for read-only analysis (`evaluate_listing`, `get_market_summary`, `get_item_price`, `list_recent_deals`, `list_my_alert_rules`), or a **`write`** token if you want Codex to create/update/delete personal alert rules (`set_alert_rule`, `delete_alert_rule`).

## Verification Steps

1. Start Codex CLI in a shell where `MCP_TOKEN` is exported and run `/mcp` to confirm `pubgoracle` and its 7 tools are listed.
2. Ask Codex:
   > "Use pubgoracle to get the market summary and list my alert rules."
3. Screenshot `config.toml` (only `bearer_token_env_var = "MCP_TOKEN"` visible), `/mcp` output, and the chat tool invocation.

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

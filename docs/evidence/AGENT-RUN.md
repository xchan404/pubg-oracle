# Agent Run Evidence — In-App AI Agent with Real LLM

**Status:** **NOT YET RUN**
**Goal:** Run the in-app AI agent (`python -m agent --demo`) against the live HTTPS MCP endpoint with a real LLM API key and record the full transcript.
**Expected:** The agent discovers 7 MCP tools, makes at least 2 tool calls (e.g. `evaluate_listing` → `set_alert_rule`), and returns a coherent final answer.

## Steps

1. Set environment variables (on EC2 or locally with the HTTPS MCP URL):
   ```bash
   export MCP_URL="https://<DOMAIN>/mcp"
   export MCP_AGENT_TOKEN="<your-write-token>"
   export LLM_PROVIDER="openai"          # or anthropic, gemini, openai_compatible
   export LLM_MODEL="gpt-4o-mini"        # or your chosen model
   export LLM_API_KEY="<your-llm-key>"
   ```

2. Run the agent:
   ```bash
   python -m agent --demo
   ```
   Or inside Docker Compose:
   ```bash
   docker compose --profile agent run --rm agent --demo
   ```

3. Record the full terminal output.

## Expected Visible Output

1. `[agent] Discovered 7 MCP tools: evaluate_listing, get_market_summary, get_item_price, list_recent_deals, list_my_alert_rules, set_alert_rule, delete_alert_rule`
2. `[step 1/8] Tool call: evaluate_listing(...)` and result
3. `[step 2/8] Tool call: set_alert_rule(...)` and result
4. Final assistant answer with valuation summary and alert rule confirmation

## Actual Result

### Demo prompt used

> TODO(Mohamed): paste the exact prompt the agent used (or the `--demo` default)

### Tools discovered at runtime

> TODO(Mohamed): paste the tools list line from agent output

### Tool calls made

> TODO(Mohamed): paste each `[step N/8] Tool call:` and `Tool result:` line

### Final answer

> TODO(Mohamed): paste the agent's final answer

## Date / Time

TODO(Mohamed): fill date and time

## LLM Provider / Model Used

TODO(Mohamed): e.g. `openai / gpt-4o-mini`

## Screenshot / Recording

TODO(Mohamed): screenshot or terminal recording filename

## Pass / Fail

TODO(Mohamed): PASS or FAIL

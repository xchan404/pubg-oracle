# Demo Video Runbook — PUBG Oracle MCP & AI Agent (8 Beats, ~6 Minutes)

> Target length: **5–8 minutes** (~6 min at normal pace). Every command below was tested cleanly before writing this runbook.
>
> **Pre-flight before hitting Record:**
> 1. Confirm `pubgoracle.duckdns.org` A record points to the current EC2 public IP (`3.85.110.43` on 2026-12-05 — check after every Learner Lab restart!).
> 2. Have `READ_TOKEN`, `MCP_AGENT_TOKEN` (`write`), and `MCP_TOKEN` exported in your shell (never `echo` raw tokens on camera).
> 3. Confirm Claude Custom Connector (`https://pubgoracle.duckdns.org/mcp`) and Codex (`codex mcp add pubgoracle ...`) are configured.
> 4. Open `https://pubgoracle.duckdns.org` and `docs/architecture.png` for Beat 1.

---

## Beat 1 — Live Deployed App & Architecture Diagram (~45 s)

- **Action / Click:** Open `https://pubgoracle.duckdns.org` in Edge, evaluate a real PUBG listing on the deployed dashboard so the live HTTPS frontend + API response are visible, then switch to `docs/architecture.png` fullscreen.
- **What to show & say:** First confirm the live deployed web application answering at `https://pubgoracle.duckdns.org`, then point left-to-right on the diagram at **AI clients (Claude, Codex, in-app agent) → IGW → Caddy (`:443` Let's Encrypt HTTPS, `403` on `/internal`, `/user`, `/rules`, `/mlops/retrain`) → `mcp :8001` (inside the red dashed `Token boundary (Bearer SHA-256)` box, zero DB access) → `api :8000` (`INTERNAL_TOKEN` + `X-User-Id`) → `db :5432` (PostgreSQL 16 on EBS, no public port) → S3 backups**.

---

## Beat 2 — MCP `tools/list` Over Live HTTPS (~40 s)

- **Command (1080p readable):**
  ```bash
  curl -sS -X POST https://pubgoracle.duckdns.org/mcp \
    -H "Authorization: Bearer $READ_TOKEN" \
    -H "Content-Type: application/json" \
    -H "Accept: application/json, text/event-stream" \
    -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' | head -c 900
  ```
- **What must appear on screen:** SSE `event: message` JSON showing the 7 tools (`evaluate_listing`, `get_market_summary`, `get_item_price`, `list_recent_deals`, `list_my_alert_rules`, `set_alert_rule`, `delete_alert_rule`), typed schemas, and `readOnlyHint` annotations (`true` vs `false`).

---

## Beat 3 — Rejection #1: Missing Token → HTTP `401` (~30 s)

- **Command:**
  ```bash
  curl -i -sS -X POST https://pubgoracle.duckdns.org/mcp \
    -H "Content-Type: application/json" \
    -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'
  ```
- **What must appear on screen:**
  `HTTP/1.1 401 Unauthorized` and JSON body `{"error":"unauthorized","detail":"Valid Bearer token required"}`.

---

## Beat 4 — Rejection #2: Wrong / Garbage Token → HTTP `401` (~30 s)

- **Command:**
  ```bash
  curl -i -sS -X POST https://pubgoracle.duckdns.org/mcp \
    -H "Authorization: Bearer wrong-token-demo" \
    -H "Content-Type: application/json" \
    -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'
  ```
- **What must appear on screen:**
  `HTTP/1.1 401 Unauthorized` and JSON body `{"error":"unauthorized","detail":"Valid Bearer token required"}` (and optionally show the `read` token calling `set_alert_rule` returning `"isError":true` `Forbidden`).

---

## Beat 5 — In-App Agent: Tool Discovery + Read Task (~60 s)

- **Command (Groq `openai/gpt-oss-20b` → `https://pubgoracle.duckdns.org/mcp`):**
  ```bash
  python -m agent "Evaluate 'level 75 glacier m416 max mummy asking 9500 EGP', list the 5 most recent deals, and check my alert rules."
  ```
- **What must appear on screen:**
  1. `[agent] Discovered 7 MCP tools: evaluate_listing, ...`
  2. `[step 1/8]` `evaluate_listing` → `[OK]`
  3. `[step 2/8]` `list_recent_deals` → `[OK]`
  4. `[step 3/8]` `list_my_alert_rules` → `[OK]`
  5. `[agent] Final answer:` summarizing fair value and alert rules.

---

## Beat 6 — In-App Agent: Create/Update Task (`--demo`) (~60 s)

- **Command:**
  ```bash
  python -m agent --demo
  ```
- **What must appear on screen:**
  1. `[agent] Discovered 7 MCP tools: ...`
  2. `[step 1/8] Tool call: evaluate_listing(...)` → `[OK]`
  3. `[step 2/8] Tool call: set_alert_rule(...)` → `[OK]` (`{"status": "created", "rule": {"id": ..., "name": "Glacier Watch", ...}}`)
  4. `[agent] Final answer:` confirming valuation + newly persisted PostgreSQL alert rule.

---

## Beat 7 — Claude Code CLI Calling Tools (~50 s)

- **Primary path (Claude Code CLI):** Run `claude mcp list` (confirming `pubgoracle: https://pubgoracle.duckdns.org/mcp (HTTP) - ✓ Connected`, token stored out of sight in `~/.claude.json` at `user` scope), then prompt Claude Code:
  > `Using the pubgoracle MCP tools, evaluate 'level 75 glacier m416 max mummy asking 9500 EGP', list recent deals, check my alert rules, and compare against the item price.`
- **Alternative path (`claude.ai` Custom Connector):** Open a new Claude chat with `pubgoracle` enabled (`Customize → Connectors → + Add → Add custom connector`, token hidden) and run the same prompt.
- **What must appear on screen:** `claude mcp list` showing `pubgoracle` connected, Claude invoking `evaluate_listing`, `list_recent_deals`, and `list_my_alert_rules` over `https://pubgoracle.duckdns.org/mcp`, and the multi-step comparison answer.

---

## Beat 8 — Codex Calling Tools (~50 s)

- **Command & Prompt:** Show `~/.codex/config.toml` (`bearer_token_env_var = "MCP_TOKEN"`, no raw token), run `codex mcp list` / `codex` `/mcp` to show `pubgoracle` + its 7 tools, then ask:
  > `Use pubgoracle to check my alert rules and evaluate 'level 75 glacier m416 max mummy asking 9500 EGP'.`
- **What must appear on screen:** `pubgoracle` tool list and Codex tool-call output from `list_my_alert_rules` / `evaluate_listing`.

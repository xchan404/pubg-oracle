# Demo Video Recording Checklist — PUBG Oracle

Tick-box list in recording order. Each scene is tied to a real feature in the repository.

---

## Pre-Flight (Off Camera)

- [ ] **Domain resolves:** `nslookup <DOMAIN>` returns the EC2 public IP
- [ ] **Stack healthy:** `docker compose ps` shows `api`, `mcp`, `caddy`, `scheduler` as Up/Healthy
- [ ] **Tokens ready:** one `write` token exported as `MCP_AGENT_TOKEN` / `PUBG_ORACLE_MCP_TOKEN`, one invalid string ready
- [ ] **LLM key set:** `LLM_API_KEY`, `LLM_PROVIDER`, `LLM_MODEL` exported in shell
- [ ] **Claude connector configured:** custom connector pointing to `https://<DOMAIN>/mcp` with Bearer token
- [ ] **Codex config ready:** `~/.codex/config.toml` has `pubg_oracle` entry with `bearer_token_env_var`
- [ ] **Mobile hotspot ready** (for T6b/T6c if recording those)
- [ ] **Screen recorder running** (OBS / built-in)
- [ ] **Microphone tested** (if doing voice narration)
- [ ] **All secrets masked** in terminal / editor (never show raw tokens on screen)

---

## Scene 1 — In-App AI Agent Multi-Step Task (~60 s)

- [ ] Show terminal with env vars set (tokens masked)
- [ ] Run: `python -m agent --demo` (or `docker compose --profile agent run --rm agent --demo`)
- [ ] **Must be visible:** `[agent] Discovered 7 MCP tools: evaluate_listing, get_market_summary, get_item_price, list_recent_deals, list_my_alert_rules, set_alert_rule, delete_alert_rule`
- [ ] **Must be visible:** `[step 1/8] Tool call: evaluate_listing(...)` → result with fair value
- [ ] **Must be visible:** `[step 2/8] Tool call: set_alert_rule(...)` → result with `"status": "created"`
- [ ] **Must be visible:** Final assistant answer summarizing valuation + alert rule

## Scene 2 — Claude Custom Connector (~45 s)

- [ ] Show Claude Settings → Connectors → `PUBG Oracle` configured (token masked)
- [ ] In a new Claude chat, ask: *"Check my PUBG Oracle alert rules, then evaluate this listing: 'level 75 glacier m416 max mummy asking 9500 EGP', and tell me if it matches."*
- [ ] **Must be visible:** Claude calls `list_my_alert_rules` and `evaluate_listing`
- [ ] **Must be visible:** Claude displays fair value, security verdict, and rule list

## Scene 3 — Codex CLI (~45 s)

- [ ] Show `cat ~/.codex/config.toml` (no raw token, only env var reference)
- [ ] Run `/mcp` in Codex — **must show** `pubg_oracle` with 7 tools
- [ ] Ask Codex: *"Use pubg_oracle to get the market summary and list my alert rules."*
- [ ] **Must be visible:** tool call results from `get_market_summary` and `list_my_alert_rules`

## Scene 4 — Authentication Rejection (~20 s)

- [ ] Run: `curl -i -s -X POST https://<DOMAIN>/mcp -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'`
- [ ] **Must be visible:** `HTTP/2 401` and `{"error":"unauthorized","detail":"Valid Bearer token required"}`
- [ ] Run same with `-H "Authorization: Bearer invalid-token-demo"`
- [ ] **Must be visible:** `HTTP/2 401` again

---

## Post-Recording

- [ ] Stop screen recorder
- [ ] **File name:** TODO(Mohamed): e.g. `pubg-oracle-demo-final.mp4`
- [ ] **Length:** TODO(Mohamed): e.g. `~3 min`
- [ ] **Review:** watch playback, confirm no secrets visible, all required elements shown
- [ ] **Upload link:** TODO(Mohamed): paste Google Drive / YouTube link
- [ ] Add the link to README.md under the Testing section

# Demo Video Recording Checklist — PUBG Oracle

Tick-box list in recording order. Each scene is tied to a real feature in the repository.

---

> **Video vs live site (2026-12-10):** the demo video `artifacts/video/mcp-demo.mp4` was recorded on 2026-12-05, before `POST /evaluate` required authentication. Beat 1 (`10.00–67.76 s`) shows an anonymous browser evaluation (fair value 6,500 EGP, still `artifacts/verify/frame-02-beat1-app.png`). Since the 2026-12-10 deploy, anonymous calls to `/evaluate` return **401**; it now needs a Telegram sign-in, the service token (mcp, bot) or the admin token ([docs/evidence/gap1-market-500.md](evidence/gap1-market-500.md)). The video was not re-recorded.

## Pre-Flight (Off Camera)

- [ ] **Update DuckDNS first (after every lab start):** get the current IP (`aws ec2 describe-instances --instance-ids i-0a52583fd325b9e87 --query 'Reservations[0].Instances[0].PublicIpAddress' --output text`) and point `pubgoracle.duckdns.org` (no hyphen) at it; check with `nslookup pubgoracle.duckdns.org`. Last done 2026-12-04 14:26 UTC → `32.202.17.167`, HTTPS verified.
- [ ] **SSH rule:** if your own IP changed, update the port-22 `/32` rule
- [ ] **On the instance:** `swapon --show` (swap on), `docker compose -f docker-compose.yml -f compose.aws.yaml ps` (`db`, `api`, `mcp`, `scheduler` healthy), `git log --oneline -1` (deployed commit)
- [x] **Stack healthy (verified 2026-12-04 13:45 UTC after stop/start):** `db`, `api`, `mcp`, `scheduler` Up (healthy) and `caddy` Up on `80`/`443`; `bot` restarting (no Telegram keys)
- [ ] **Tokens ready:** one `write` token exported as `MCP_AGENT_TOKEN` / `PUBG_ORACLE_MCP_TOKEN`, one invalid string ready
- [ ] **LLM key set:** `LLM_API_KEY`, `LLM_PROVIDER`, `LLM_MODEL` exported in shell / `.env`
- [ ] **Claude connector configured:** custom connector pointing to `https://pubgoracle.duckdns.org/mcp` with Bearer token
- [ ] **Codex config ready:** `~/.codex/config.toml` has `pubg_oracle` entry with `bearer_token_env_var` pointing to `https://pubgoracle.duckdns.org/mcp`
- [ ] **Mobile hotspot ready** (for `T6b`/`T6c` if recording those)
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

- [ ] Run: `curl -i -s -X POST https://pubgoracle.duckdns.org/mcp -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'`
- [ ] **Must be visible:** `HTTP/1.1 401 Unauthorized` (or `HTTP/2 401`) and `{"error":"unauthorized","detail":"Valid Bearer token required"}`
- [ ] Run same with `-H "Authorization: Bearer invalid-token-demo"`
- [ ] **Must be visible:** `401 Unauthorized` again

---

## Post-Recording

- [ ] Stop screen recorder
- [x] **File name:** `artifacts/video/mcp-demo.mp4` (source: [evidence/CAPTURE-REPORT.md](evidence/CAPTURE-REPORT.md))
- [x] **Length:** 420.27 s (7.00 min), 15,184,116 bytes, 1920×1080 (CAPTURE-REPORT.md; `ffprobe` on 2026-12-10: `duration=420.266666`, `size=15184116`)
- [ ] **Review:** watch playback, confirm no secrets visible, all required elements shown
- [ ] **Upload link:** https://drive.google.com/file/d/1XtL49kuxm7Ct8RCYtLXh0e3Us3BEWGc3/view — **not publicly accessible yet**: an anonymous request on 2026-12-10 got `HTTP 401` and the download endpoint redirected to the Google sign-in page. Set Drive sharing to *Anyone with the link* (Viewer), then tick this box.
- [ ] Add the link to README.md under the Testing section

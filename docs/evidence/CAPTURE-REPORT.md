# Capture Report — PUBG Oracle MCP Bonus Evidence

**Date:** 2026-12-05 (EET / UTC+2)  
**Branch / Commit:** `azure-bonus` / `7eb3798`  
**Live Server:** `https://pubgoracle.duckdns.org` (`3.85.110.43`, EC2 `i-0a52583fd325b9e87`)  
**Status:** **PARTIAL** (Preflight, Codex CLI, Live App, In-App Agent, Auth/RBAC rejections, 6-minute Demo Video without Beat 7, and Claude Code `claude mcp list` ✓ Connected capture are complete; Claude Code prompt execution & Beat 7 video insertion remain NOT DONE due to Anthropic account quota limit: `You've hit your limit · resets Dec 7, 11am (Africa/Cairo)`)

---

## 1. Preflight Summary (`docs/evidence/capture-preflight.txt`)

- **DNS:** `pubgoracle.duckdns.org` → `3.85.110.43` (A, TTL 60)
- **`GET /healthz`:** `HTTP/1.1 200 OK` (`{"status":"ok"}`)
- **`POST /mcp` (no token):** `HTTP/1.1 401 Unauthorized` (`{"error":"unauthorized","detail":"Valid Bearer token required"}`)
- **`POST /mcp` (wrong token):** `HTTP/1.1 401 Unauthorized` (`{"error":"unauthorized","detail":"Valid Bearer token required"}`)
- **`POST /mcp` `initialize` (`claude` read token redacted):** `HTTP/1.1 200 OK` (`text/event-stream`, server `pubg-oracle`)
- **`POST /mcp` `tools/list` (`claude` read token redacted):** `HTTP/1.1 200 OK`, 7 tools (`evaluate_listing`, `get_market_summary`, `get_item_price`, `list_recent_deals`, `list_my_alert_rules`, `set_alert_rule`, `delete_alert_rule`)
- **`POST /mcp` `set_alert_rule` (`claude` read token redacted):** `HTTP/1.1 200 OK`, `isError: true` (`Forbidden: user 'claude' has role 'read'; 'write' role required`)

---

## 2. Deliverables Produced & Status

| Artifact | Status | Details |
|---|---|---|
| [docs/DEMO-RUNBOOK.md](../DEMO-RUNBOOK.md) | **DONE** | Restored 8-beat runbook extended so Beat 1 opens the live app at `https://pubgoracle.duckdns.org` first. |
| [docs/evidence/capture-preflight.txt](capture-preflight.txt) | **DONE** | Raw preflight curl checks against `https://pubgoracle.duckdns.org`. |
| [docs/evidence/codex-run.txt](codex-run.txt) | **DONE** | Non-interactive `codex exec -m gpt-5.6-luna` transcript invoking `list_my_alert_rules`, `list_recent_deals`, and `evaluate_listing`. |
| [screenshots/codex-01-mcp-list.png](../../screenshots/codex-01-mcp-list.png) | **DONE** | `1920x1080` PNG (`52 KB`+) showing `[mcp_servers.pubgoracle]` (`bearer_token_env_var = "MCP_TOKEN"`) and `codex mcp get pubgoracle`. |
| [screenshots/codex-02-tool-call.png](../../screenshots/codex-02-tool-call.png) | **DONE** | `1920x1080` PNG showing live `codex exec` calling `list_my_alert_rules` & `evaluate_listing` (`5380 EGP`, `OVERPRICED`). |
| [screenshots/claude-01-mcp-list.png](../../screenshots/claude-01-mcp-list.png) | **DONE** | `1920x1080` PNG (`52,054` bytes) showing `claude mcp list` → `pubgoracle: https://pubgoracle.duckdns.org/mcp (HTTP) - ✓ Connected` (`Claude Code 2.1.83`). |
| `screenshots/claude-02-tool-call.png` | **NOT DONE** | Auth succeeded, but Anthropic API returned usage quota limit: `You've hit your limit · resets Dec 7, 11am (Africa/Cairo)` (both default & `--model haiku`). |
| `screenshots/claude-03-answer.png` | **NOT DONE** | Same `You've hit your limit · resets Dec 7, 11am (Africa/Cairo)` quota block. |
| `artifacts/raw/beat7-claude.webm` | **NOT DONE** | Not recorded due to Claude account usage limit (`resets Dec 7, 11am (Africa/Cairo)`). |
| `artifacts/video/mcp-demo.mp4` | **PARTIAL** | `1920x1080`, `h264`, `30 fps`, `aac`, **`365.14s` (`6.09 min`)**, `13,985,202` bytes, burned-in RTL Egyptian Arabic captions — complete for Intro, Beats 1–6, Beat 8, and Outro; **NOT rebuilt with Beat 7** because Beat 7 could not run cleanly without mocking. |
| `artifacts/video/captions.ass` | **DONE** | UTF-8-BOM ASS subtitle track with Unicode RTL embedding (`\u202b...\u202c`) + LTR isolation (`\u2066...\u2069`) for technical terms. |
| `artifacts/verify/frame-*.png` | **DONE** | 10 visual check frames extracted across `mcp-demo.mp4` and visually verified. |
| [screenshots/INDEX.md](../../screenshots/INDEX.md) | **DONE** | Updated screenshot & verification frame inventory. |

---

## 3. Beat Checklist (`artifacts/video/mcp-demo.mp4`)

- [x] **Intro (`0.00–10.00s`):** Title card (`PUBG Oracle — MCP & AI Agent`, live HTTPS endpoint).
- [x] **Beat 1 (`10.00–67.76s`):** Live deployed dashboard at `https://pubgoracle.duckdns.org` evaluating a PUBG listing, followed by `docs/architecture.png`.
- [x] **Beat 2 (`67.76–107.76s`):** `POST /mcp` `tools/list` returning `HTTP/1.1 200 OK` SSE and all 7 tools with schemas and `readOnlyHint`.
- [x] **Beat 3 (`107.76–139.76s`):** `POST /mcp` without Bearer token rejected with `HTTP/1.1 401 Unauthorized`.
- [x] **Beat 4 (`139.76–175.76s`):** Wrong token rejected with `401 Unauthorized`, plus read-only token denied `set_alert_rule` (`isError: true`, `Forbidden`).
- [x] **Beat 5 (`175.76–225.76s`):** `python -m agent` (Groq `openai/gpt-oss-20b`) discovering 7 MCP tools dynamically and completing read loop (`list_my_alert_rules`, `list_recent_deals`, `evaluate_listing`).
- [x] **Beat 6 (`225.76–275.76s`):** `python -m agent --demo` running `evaluate_listing` + `set_alert_rule` (`Glacier Watch`, Rule ID 3 in PostgreSQL).
- [ ] **Beat 7 (`Claude Code CLI`):** **NOT DONE** — `claude mcp add -s user --transport http pubgoracle https://pubgoracle.duckdns.org/mcp` and `claude mcp list` (`✓ Connected`) succeeded, and OAuth login succeeded, but prompt execution hit `You've hit your limit · resets Dec 7, 11am (Africa/Cairo)`. No placeholder inserted into `mcp-demo.mp4`.
- [x] **Beat 8 (`275.76–354.96s`):** OpenAI Codex CLI (`codex mcp get pubgoracle` + `codex exec -m gpt-5.6-luna`) invoking `pubgoracle` tools over HTTPS.
- [x] **Outro (`354.96–365.14s`):** Closing card (`github.com/xchan404/pubg-oracle`, commit `7eb3798`).

---

## 4. Needs Mohamed

1. **Wait for Claude quota reset (`Dec 7, 11am Africa/Cairo`) or provide an `ANTHROPIC_API_KEY` for Beat 7:**
   - Claude Code is now signed in and `pubgoracle` is `✓ Connected` in `~/.claude.json`, so once quota resets (or an `ANTHROPIC_API_KEY` is exported / `/extra-usage` is enabled), running one prompt finishes `claude-02-tool-call.png`, `claude-03-answer.png`, Beat 7, and rebuilding `mcp-demo.mp4`.

---

## 5. Decisions Made Mid-Run

1. **Claude Code CLI scope (`-s user`):** Registered `pubgoracle` using `claude mcp add -s user --transport http pubgoracle https://pubgoracle.duckdns.org/mcp --header "Authorization: Bearer ..."` (flags verified via `claude mcp add --help`) so no `.mcp.json` secret file is created inside the repository.
2. **Stopped cleanly on `401 OAuth access token is invalid.`:** Followed hard rules not to enter passwords/MFA or fake frames; captured only the genuinely working `claude mcp list` proof (`screenshots/claude-01-mcp-list.png`) and marked Beat 7 tool-call/answer screenshots and video rebuild **NOT DONE**.
3. **ConPTY + `xterm.js` terminal recording:** Because the sandboxed desktop (`WinSta0\exebox-...`) denies `gdigrab`/`ImageGrab`/`PrintWindow`, live PowerShell/ConPTY (`pywinpty`) terminal sessions were captured through `xterm.js` in Edge (`1920x1080`).
4. **Codex model `-m gpt-5.6-luna`:** `~/.codex/config.toml` defaulted to unsupported `gpt-5.5`; passed `-m gpt-5.6-luna` on CLI per `~/.codex/models_cache.json`.
5. **Subtitle direction fix (`\u202b` + `\u2066...\u2069`):** Preserved RTL clause order alongside LTR English technical identifiers in `Segoe UI` `40pt`.
6. **Large media left untracked:** Video and frame verification assets under `artifacts/` are kept out of git.

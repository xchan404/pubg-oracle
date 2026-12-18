# Capture Report — PUBG Oracle MCP Bonus Evidence

**Date:** 2026-12-05 (initial capture), 2026-12-10 (Beat 7 completion after Claude quota reset) & 2026-12-18 (Beat 7b, `claude.ai` custom connector)  
**Branch / Commit:** Local MCP evidence update on branch `azure-bonus` (HEAD `196aab1`)  
**Live Server:** `https://pubgoracle.duckdns.org` (re-verified live on `44.202.62.226`, EC2 `i-0a52583fd325b9e87`)  
**Status:** **COMPLETE** (All 8 beats plus Beat 7b recorded live against `https://pubgoracle.duckdns.org`, 7 Claude/Codex screenshots, and final `mcp-demo.mp4` at `454.59s` / `7.58 min` with burned-in RTL Egyptian Arabic captions)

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
| [screenshots/claude-02-tool-call.png](../../screenshots/claude-02-tool-call.png) | **DONE** | `1920x1080` PNG showing live Claude Code CLI (`claude-sonnet-4-6`) invoking `pubgoracle/list_my_alert_rules`, `pubgoracle/list_recent_deals`, and `pubgoracle/evaluate_listing` over HTTPS (`completed`). |
| [screenshots/claude-03-answer.png](../../screenshots/claude-03-answer.png) | **DONE** | `1920x1080` PNG showing Claude Code CLI final 4-bullet summary (`OVERPRICED`, `5,380 EGP` vs `9,500 EGP` ask, trust `50/100`, `result: success in 8.9s`). |
| [screenshots/claude-04-connector-settings.png](../../screenshots/claude-04-connector-settings.png) | **DONE** | `776x1030` PNG (2026-12-18) of the `claude.ai` custom connector `Pubgoracle MCP` (`https://pubgoracle.duckdns.org/mcp`, **Connected**); no token on screen. |
| [screenshots/claude-05-connector-tool-call.png](../../screenshots/claude-05-connector-tool-call.png) | **DONE** | `776x1030` PNG (2026-12-18) of a `claude.ai` chat calling `evaluate_listing` and `list_my_alert_rules` through the connector; `evaluate_listing` request and response expanded (`5380`, `OVERPRICED`). |
| `artifacts/raw/beat7-claude.webm` | **DONE** | `1920x1080`, `55.12s`, `5,641,314` bytes, live unbuffered Claude Code MCP run over ConPTY + `xterm.js`. |
| `artifacts/video/mcp-demo.mp4` | **DONE** | `1920x1080`, `h264`, `30 fps`, `aac`, **`454.59s` (`7.58 min`)**, `15,639,656` bytes, burned-in RTL Egyptian Arabic captions — complete across Intro, all **8 beats**, Beat 7b and Outro. Beat 7b (34.33 s) was spliced in on 2026-12-18; the 2026-12-10 cut was `420.27s`, `15,184,116` bytes. |
| `artifacts/video/captions.ass` | **DONE** | UTF-8-BOM ASS subtitle track with Unicode RTL embedding (`\u202b...\u202c`) + LTR isolation (`\u2066...\u2069`) for technical terms across Intro, Beats 1–8, Beat 7b, and Outro. |
| `artifacts/verify/frame-*.png` | **DONE** | 11 visual check frames extracted across `mcp-demo.mp4` (`frame-01-intro.png` through `frame-11-outro.png`) and visually verified. |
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
- [x] **Beat 7 (`275.76–330.88s`, `Claude Code CLI`):** **DONE** — Live `claude -p --allowedTools "mcp__pubgoracle__*"` (`claude-sonnet-4-6`) invoking `list_my_alert_rules`, `list_recent_deals`, and `evaluate_listing` over `https://pubgoracle.duckdns.org/mcp` (`5,380 EGP` vs `9,500 EGP`, `OVERPRICED`, `8.9s`).
- [x] **Beat 7b (`330.88–365.21s`, `claude.ai` custom connector, 2026-12-18):** **DONE** — Connector page (`Pubgoracle MCP`, **Connected**), a `claude.ai` chat calling `evaluate_listing` and `list_my_alert_rules` (`5,380 EGP` vs `9,500 EGP`, `OVERPRICED`, no alert rules), and the expanded `evaluate_listing` request and response. Waiting time shown at 4× speed and captioned as such.
- [x] **Beat 8 (`365.21–444.57s`):** OpenAI Codex CLI (`codex mcp get pubgoracle` + `codex exec -m gpt-5.6-luna`) invoking `pubgoracle` tools over HTTPS.
- [x] **Outro (`444.57–454.57s`):** Closing card (`github.com/xchan404/pubg-oracle`, `pubgoracle.duckdns.org`, In-App Agent + Claude Code + Codex CLI).

---

## 4. Needs Mohamed

None — all MCP bonus captures (all 5 client screenshots and all 8 video beats) are complete and verified. *(Note: EC2 `i-0a52583fd325b9e87` and `https://pubgoracle.duckdns.org` remain running in the current AWS session.)*

---

## 5. Decisions Made Mid-Run

1. **Claude Code CLI scope (`-s user`):** Registered `pubgoracle` using `claude mcp add -s user --transport http pubgoracle https://pubgoracle.duckdns.org/mcp --header "Authorization: Bearer ..."` (flags verified via `claude mcp add --help`) so no `.mcp.json` secret file is created inside the repository.
2. **Stopped cleanly on `401 OAuth access token is invalid.`:** Followed hard rules not to enter passwords/MFA or fake frames; captured only the genuinely working `claude mcp list` proof (`screenshots/claude-01-mcp-list.png`) and marked Beat 7 tool-call/answer screenshots and video rebuild **NOT DONE**.
3. **ConPTY + `xterm.js` terminal recording:** Because the sandboxed desktop (`WinSta0\exebox-...`) denies `gdigrab`/`ImageGrab`/`PrintWindow`, live PowerShell/ConPTY (`pywinpty`) terminal sessions were captured through `xterm.js` in Edge (`1920x1080`).
4. **Codex model `-m gpt-5.6-luna`:** `~/.codex/config.toml` defaulted to unsupported `gpt-5.5`; passed `-m gpt-5.6-luna` on CLI per `~/.codex/models_cache.json`.
5. **Subtitle direction fix (`\u202b` + `\u2066...\u2069`):** Preserved RTL clause order alongside LTR English technical identifiers in `Segoe UI` `40pt`.
6. **Large media left untracked:** Video and frame verification assets under `artifacts/` are kept out of git.

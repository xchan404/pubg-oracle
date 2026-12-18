# Screenshots Index — PUBG Oracle MCP & AI Agent

Captured against the live deployment at `https://pubgoracle.duckdns.org` (`2026-12-05` initial capture; `2026-12-10` Beat 7 completion; `2026-12-18` `claude.ai` custom connector).

| File | Resolution | Status | Description |
|---|---|---|---|
| [codex-01-mcp-list.png](codex-01-mcp-list.png) | `1920x1080` | **DONE** | `~/.codex/config.toml` `[mcp_servers.pubgoracle]` (`url = "https://pubgoracle.duckdns.org/mcp"`, `bearer_token_env_var = "MCP_TOKEN"`, no raw secret stored) and `codex mcp get pubgoracle` (`enabled: true`, `transport: streamable_http`). |
| [codex-02-tool-call.png](codex-02-tool-call.png) | `1920x1080` | **DONE** | Live `codex exec -m gpt-5.6-luna` session discovering and invoking `pubgoracle/list_my_alert_rules` and `pubgoracle/evaluate_listing` over HTTPS (`5380 EGP`, `OVERPRICED`, `tokens used 41,307`). |
| [claude-01-mcp-list.png](claude-01-mcp-list.png) | `1920x1080` | **DONE** | Live `claude mcp list` output confirming `pubgoracle: https://pubgoracle.duckdns.org/mcp (HTTP) - ✓ Connected` in Claude Code CLI (`2.1.83`). |
| [claude-02-tool-call.png](claude-02-tool-call.png) | `1920x1080` | **DONE** | Live `claude -p` (`claude-sonnet-4-6`) executing `pubgoracle/list_my_alert_rules`, `pubgoracle/list_recent_deals`, and `pubgoracle/evaluate_listing` over `https://pubgoracle.duckdns.org/mcp` (captured mid-execution before final summary). |
| [claude-03-answer.png](claude-03-answer.png) | `1920x1080` | **DONE** | Live `claude -p` final 4-bullet evaluation summary (`5,380 EGP` fair value vs `9,500 EGP` ask, `OVERPRICED`, trust `50/100`, `result: success in 8.9s`). |

| [claude-04-connector-settings.png](claude-04-connector-settings.png) | `776x1030` | **DONE** | `claude.ai` custom connector `Pubgoracle MCP` (`https://pubgoracle.duckdns.org/mcp`), status **Connected** (2026-12-18). No token on screen. |
| [claude-05-connector-tool-call.png](claude-05-connector-tool-call.png) | `776x1030` | **DONE** | `claude.ai` chat calling `evaluate_listing` and `list_my_alert_rules` through the connector, with the `evaluate_listing` request and response expanded (`5380`, `OVERPRICED`) (2026-12-18). |

## Verification Frames (`artifacts/verify/`)

Eleven frames extracted from the 2026-12-10 cut of `artifacts/video/mcp-demo.mp4` (`1920x1080`, `420.27s` / `7.00 min`) for visual inspection. In the 2026-12-18 cut (`454.59s`), Beat 7b is inserted at `330.88s`, so frames 10 and 11 sit `34.33s` later (`430.21s`, `449.57s`):
- `frame-01-intro.png` (`t=6.00s`) — Intro card + Arabic caption mentioning `AI Agent`, `Claude Code`, and `Codex CLI`
- `frame-02-beat1-app.png` (`t=25.00s`) — Live dashboard at `https://pubgoracle.duckdns.org` evaluating a listing (`6,500` EGP fair value, `OVERPRICED`)
- `frame-03-beat1-arch.png` (`t=50.00s`) — `docs/architecture.png` network/token isolation walkthrough
- `frame-04-beat2-tools.png` (`t=89.76s`) — `POST /mcp` `tools/list` (`HTTP/1.1 200 OK`, SSE, 7 tools + `readOnlyHint` + schemas)
- `frame-05-beat3-no-token.png` (`t=127.76s`) — Missing Bearer token rejected (`HTTP/1.1 401 Unauthorized`)
- `frame-06-beat4-wrong-token.png` (`t=159.76s`) — Wrong token rejected (`401 Unauthorized`) + `read` role `set_alert_rule` denied (`isError: true`, `Forbidden`)
- `frame-07-beat5-agent-read.png` (`t=213.76s`) — `python -m agent` runtime 7-tool discovery + read loop + final summary
- `frame-08-beat6-agent-demo.png` (`t=263.76s`) — `python -m agent --demo` calling `evaluate_listing` then `set_alert_rule` (`Glacier Watch`, Rule ID 3 in PostgreSQL)
- `frame-09-beat7-claude.png` (`t=319.76s`) — `Claude Code CLI` (`claude-sonnet-4-6`) invoking `list_my_alert_rules`, `list_recent_deals`, `evaluate_listing` and displaying valuation summary
- `frame-10-beat8-codex.png` (`t=395.88s`) — `Codex CLI` executing `list_my_alert_rules` and `evaluate_listing`
- `frame-11-outro.png` (`t=415.24s`) — Closing card (`github.com/xchan404/pubg-oracle`, `pubgoracle.duckdns.org`)

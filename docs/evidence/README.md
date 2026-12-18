# Evidence Index — Bonus Part 2 (MCP, Agent, Connectors)

**Core tests T1–T8 (one table, 2026-12-10):** [test-matrix.md](test-matrix.md). R6 measured comparison: [r6-improvements.md](r6-improvements.md). `/market` 500 fix: [gap1-market-500.md](gap1-market-500.md).

| Evidence File | Description | Status |
|---------------|-------------|--------|
| [DEPLOYMENT.md](DEPLOYMENT.md) | EC2 + SG + EBS + Caddy HTTPS deployment (`pubgoracle.duckdns.org`, `3.88.249.194`) | **DONE** (2026-11-30) — [security-group.txt](../aws-evidence/security-group.txt), [deploy.txt](../aws-evidence/deploy.txt) |
| [MCP-AUTH.md](MCP-AUTH.md) | Live HTTPS MCP auth, RBAC, port isolation, Caddy 403 checks (`a`–`g`) | **DONE** (2026-11-30) — [aws-evidence/](../aws-evidence/) |
| [T6b.md](T6b.md) | External connect to DB port 5432 → timeout | **DONE** (2026-12-04) — timed out, see [postgres/06](../aws-evidence/postgres/06-isolation-outside.md) |
| [T6c.md](T6c.md) | SSH from unauthorized IP (mobile hotspot) → timeout | **DONE** (2026-12-04) — timed out |
| [AGENT-RUN.md](AGENT-RUN.md) | In-app AI agent run with real LLM key | **DONE** (2026-12-10 live transcript; 2026-12-05 video) — 7 tools discovered, `evaluate_listing` → `set_alert_rule` |
| [CLAUDE-CONNECTOR.md](CLAUDE-CONNECTOR.md) | Claude custom connector setup and tool calls | **DONE** (Claude Code CLI 2026-12-05/10; Claude app connector call 2026-12-10; `claude.ai` connector screenshots and video Beat 7b 2026-12-18) |
| [CODEX.md](CODEX.md) | Codex CLI MCP connection and tool calls | **DONE** (2026-12-05) — 3 tools `(completed)`, [codex-run.txt](codex-run.txt) |

## Related

- **AWS infrastructure evidence (Milestone A + live outputs):** [../aws-evidence/README.md](../aws-evidence/README.md)
- **Bonus self-check checklist:** [../bonus-checklist.md](../bonus-checklist.md)
- **Deployment runbook with verification commands:** [../DEPLOYMENT.md](../DEPLOYMENT.md)

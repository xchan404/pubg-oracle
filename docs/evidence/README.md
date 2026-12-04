# Evidence Index — Bonus Part 2 (MCP, Agent, Connectors)

| Evidence File | Description | Status |
|---------------|-------------|--------|
| [DEPLOYMENT.md](DEPLOYMENT.md) | EC2 + SG + EBS + Caddy HTTPS deployment (`pubgoracle.duckdns.org`, `3.88.249.194`) | **DONE** (2026-11-30) — [security-group.txt](../aws-evidence/security-group.txt), [deploy.txt](../aws-evidence/deploy.txt) |
| [MCP-AUTH.md](MCP-AUTH.md) | Live HTTPS MCP auth, RBAC, port isolation, Caddy 403 checks (`a`–`g`) | **DONE** (2026-11-30) — [aws-evidence/](../aws-evidence/) |
| [T6b.md](T6b.md) | External connect to DB port 5432 → timeout | **DONE** (2026-12-04) — timed out, see [postgres/06](../aws-evidence/postgres/06-isolation-outside.md) |
| [T6c.md](T6c.md) | SSH from unauthorized IP (mobile hotspot) → timeout | **DONE** (2026-12-04) — timed out |
| [AGENT-RUN.md](AGENT-RUN.md) | In-app AI agent run with real LLM key | NOT DONE (`LLM_API_KEY` not yet set on EC2) |
| [CLAUDE-CONNECTOR.md](CLAUDE-CONNECTOR.md) | Claude custom connector setup and tool calls | NOT DONE |
| [CODEX.md](CODEX.md) | Codex CLI MCP connection and tool calls | NOT DONE |

## Related

- **AWS infrastructure evidence (Milestone A + live outputs):** [../aws-evidence/README.md](../aws-evidence/README.md)
- **Bonus self-check checklist:** [../bonus-checklist.md](../bonus-checklist.md)
- **Deployment runbook with verification commands:** [../DEPLOYMENT.md](../DEPLOYMENT.md)

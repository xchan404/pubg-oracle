# Manual steps — what only a person can do

Status re-checked on 13 December 2026 against `main` and the AWS account. Items done by the team are listed with their evidence; the open items need a human (credentials, accounts, teammates, Canvas).

## Done

- [x] Domain, HTTPS, security-group hardening, EC2 deploy, MCP/Caddy checks — [evidence/DEPLOYMENT.md](evidence/DEPLOYMENT.md), [evidence/MCP-AUTH.md](evidence/MCP-AUTH.md)
- [x] LLM key on EC2 and a live agent run — [evidence/AGENT-RUN.md](evidence/AGENT-RUN.md) (2026-12-10, Groq `openai/gpt-oss-20b`)
- [x] Claude and Codex connected to `https://pubgoracle.duckdns.org/mcp` — [evidence/CLAUDE-CONNECTOR.md](evidence/CLAUDE-CONNECTOR.md), [evidence/CODEX.md](evidence/CODEX.md)
- [x] T6b and T6c (5432 from outside, SSH from a phone hotspot) — [evidence/T6b.md](evidence/T6b.md), [evidence/T6c.md](evidence/T6c.md)
- [x] Three decision records — [decisions/](decisions/README.md)
- [x] Team table with lead areas and student IDs — [CONTRIBUTIONS.md](CONTRIBUTIONS.md), README → *Team and contributions*
- [x] Demo video recorded and shared publicly — `artifacts/video/mcp-demo.mp4` (454.59 s), link in [DEMO-CHECKLIST.md](DEMO-CHECKLIST.md)
- [x] PostgreSQL migration merged (PR #1, squash merge, no AI trailers on `main`)

## Open (needs a person)

- [ ] **Update DuckDNS now:** on 13 December 2026 the instance runs at `34.227.172.245` (`aws ec2 describe-instances`) but `pubgoracle.duckdns.org` still returns `44.202.62.226`, so the domain does not answer. Set `pubgoracle` to the current IP (repeat after every lab restart; [DEMO-RUNBOOK.md](DEMO-RUNBOOK.md) Part A).
- [ ] **SSH rule:** your public IP on 13 December 2026 (`196.137.16.84`) is not in the port-22 rule of `sg-0a3c55542b8ad80a4`; add it as a `/32` if you need SSH.
- [ ] **AWS console screenshots** (VPC, subnets, route tables, security group, EC2, EBS, S3) for the Milestone B checkpoint and the report: the repository holds CLI output only ([MILESTONE_B_CHECKPOINT.md](MILESTONE_B_CHECKPOINT.md) section 3).
- [ ] **Teammates' own commits:** all commits are under Mohamed Soliman's identities ([CONTRIBUTIONS.md](CONTRIBUTIONS.md)). Each member should commit their own work under their own `git config user.name` / `user.email` before submission.
- [ ] **Telegram bot (optional):** real `API_ID`, `API_HASH`, `BOT_TOKEN`, `MY_CHAT_ID` in the instance's `.env`, then `docker compose -f docker-compose.yml -f compose.aws.yaml up -d bot`. Without them the bot container restarts (T2).
- [ ] **Before a live demo:** start the Learner Lab, update DuckDNS to the new public IP (it changes after every stop/start), update the SSH `/32` rule if your own IP changed, then follow [DEMO-CHECKLIST.md](DEMO-CHECKLIST.md).
- [ ] **T5 test resources:** `vol-063786c935f8a2fbe` (`available`) and `snap-019dd6a7e93e280d2` (`completed`) still exist on 13 December 2026, kept on the owner's decision; delete them at cleanup ([technical-report.md](technical-report.md) §11).
- [ ] **Submit on Canvas:** this repository (`main`) for CSE363 + the AI Agent & MCP bonus, and `xchan404/pubg-oracle-azure` for the Azure bonus.

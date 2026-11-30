# Manual TODO — Things Only You Can Do

Everything verified automatically or live on `pubgoracle.duckdns.org` (`3.88.249.194`) is already done. Only items requiring your own credentials, mobile hotspot, client accounts, team info, or video recording remain below.

---

## Checklist

- [x] **Domain + A record (`pubgoracle.duckdns.org` → `3.88.249.194`), SG hardening (`80`/`443` open, `8000`/`8001` closed, `22` IP-only), EC2 deploy, and MCP/Caddy checks `a`–`g`** — DONE (2026-11-30; see [docs/evidence/DEPLOYMENT.md](evidence/DEPLOYMENT.md) and [docs/evidence/MCP-AUTH.md](evidence/MCP-AUTH.md))
- [ ] **Set `LLM_API_KEY` in EC2 `~/pubg-oracle/.env`** (currently empty), then run `python -m agent --demo` (or `docker compose --profile agent run --rm agent --demo`) and paste transcript into [docs/evidence/AGENT-RUN.md](evidence/AGENT-RUN.md)
- [ ] **Optional for Telegram bot:** put real `API_ID`, `API_HASH`, `BOT_TOKEN`, `MY_CHAT_ID` in EC2 `~/pubg-oracle/.env` and run `docker compose -f docker-compose.yml -f compose.aws.yaml up -d bot`
- [ ] **T6b and T6c from a phone hotspot** — run from a different public IP and paste outputs/screenshots into [docs/evidence/T6b.md](evidence/T6b.md) and [docs/evidence/T6c.md](evidence/T6c.md)
- [ ] **Connect Claude and Codex** to `https://pubgoracle.duckdns.org/mcp` — create/export a `write` token, test tools, and add screenshots in [docs/evidence/CLAUDE-CONNECTOR.md](evidence/CLAUDE-CONNECTOR.md) and [docs/evidence/CODEX.md](evidence/CODEX.md)
- [ ] **Fill team names and roles** in [README.md](../README.md#team-and-contributions) (lines 241–246) and [docs/CONTRIBUTIONS.md](CONTRIBUTIONS.md) (lines 23–28); have each teammate configure `git config user.name` / `user.email` and make their own commits
- [ ] **Set your own `git user.name` and `git user.email`** to your real name
- [ ] **Record the demo video** following [docs/DEMO-CHECKLIST.md](DEMO-CHECKLIST.md) and add the upload link
- [ ] **Final sweep:** run `grep -rn --exclude=MANUAL-TODO.md "TODO(Mohamed)" docs/ README.md` and clear every remaining marker

---

## Remaining `TODO(Mohamed)` Markers (by file and line)

### README.md
| Line | Content |
|------|---------|
| 241 | Team table — Mohamed Soliman role, areas, commits/PRs |
| 242 | Team table — Ahmed Ebrahem role, areas, commits/PRs |
| 243 | Team table — Mahmoud Emad role, areas, commits/PRs |
| 244 | Team table — Kareem Mahmoud role, areas, commits/PRs |
| 245 | Team table — 5th member name, ID, role, areas, commits/PRs |
| 246 | Team table — 6th member name, ID, role, areas, commits/PRs |

### docs/CONTRIBUTIONS.md
| Line | Content |
|------|---------|
| 23–28 | Per-member git names and key commits/PRs |

### docs/DEMO-CHECKLIST.md
| Line | Content |
|------|---------|
| 57 | Demo video file name |
| 58 | Demo video length |
| 60 | Demo video upload link |

### docs/evidence/AGENT-RUN.md
| Line | Content |
|------|---------|
| 40 | Demo prompt used |
| 44 | Tools discovered |
| 48 | Tool calls made |
| 52 | Final answer |
| 56 | Date/time |
| 60 | LLM provider/model |
| 64 | Screenshot filename |
| 68 | Pass/fail |

### docs/evidence/CLAUDE-CONNECTOR.md
| Line | Content |
|------|---------|
| 29 | Connector configured? |
| 33 | Tools discovered |
| 37 | Chat with tool calls |
| 41 | Date/time |
| 45 | Screenshot filenames |
| 49 | Pass/fail |

### docs/evidence/CODEX.md
| Line | Content |
|------|---------|
| 35 | Config set up? |
| 39 | /mcp output |
| 43 | Chat with tool calls |
| 47 | Date/time |
| 51 | Screenshot filenames |
| 55 | Pass/fail |

### docs/evidence/T6b.md
| Line | Content |
|------|---------|
| 35 | Real terminal output |
| 43 | Date/time |
| 47 | Screenshot filename |
| 51 | Pass/fail |

### docs/evidence/T6c.md
| Line | Content |
|------|---------|
| 38 | Real terminal output |
| 46 | Date/time |
| 50 | Screenshot filename |
| 54 | Pass/fail |

---

**Remaining `TODO(Mohamed)` lines outside this file: 43 lines (69 occurrences)** across 8 files

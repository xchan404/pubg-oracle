# Manual TODO — Things Only You Can Do

Everything below requires a real environment, real credentials, or real people. Complete them in roughly this order.

---

## Checklist

- [ ] **Run pytest on Python 3.11+** and confirm the real number in README (currently verified as 221 passed on Python 3.12 locally — re-confirm on EC2 / final environment)
- [ ] **Set up real `.env`** with domain, Telegram creds, `INTERNAL_TOKEN`, `ADMIN_DASHBOARD_TOKEN`, MCP tokens
- [ ] **Deploy to EC2** with ports 80/443 open and 8000/8001 closed; `docker compose -f docker-compose.yml -f compose.aws.yaml up -d --build`
- [ ] **Run the verification checks** (a–g in [docs/DEPLOYMENT.md](DEPLOYMENT.md#verification-checks)) and fill results in [docs/evidence/MCP-AUTH.md](evidence/MCP-AUTH.md); add screenshots
- [ ] **T6b from external network** — TCP connect to port 5432, fill [docs/evidence/T6b.md](evidence/T6b.md)
- [ ] **T6c from mobile hotspot** — SSH from unauthorized IP, fill [docs/evidence/T6c.md](evidence/T6c.md)
- [ ] **Connect Claude** — custom connector, verify 7 tools, screenshot. Fill [docs/evidence/CLAUDE-CONNECTOR.md](evidence/CLAUDE-CONNECTOR.md)
- [ ] **Connect Codex** — `~/.codex/config.toml`, `/mcp`, verify tools. Fill [docs/evidence/CODEX.md](evidence/CODEX.md)
- [ ] **Run the agent with a real LLM key** — `python -m agent --demo`, save transcript. Fill [docs/evidence/AGENT-RUN.md](evidence/AGENT-RUN.md)
- [ ] **Fill team names and roles** in [README.md](../README.md#team-and-contributions) (lines 241–246) and [docs/CONTRIBUTIONS.md](CONTRIBUTIONS.md) (lines 23–28)
- [ ] **Make teammates commit under their own names** — each person: `git config user.name "Name"` then at least one commit
- [ ] **Set your own git user.name/email** to your real name
- [ ] **Record the demo video** following [docs/DEMO-CHECKLIST.md](DEMO-CHECKLIST.md), add upload link
- [ ] **Final sweep:** `grep -rn --exclude=MANUAL-TODO.md "TODO(Mohamed)" docs/ README.md` and clear every remaining marker (then check off this file)

---

## All TODO(Mohamed) Markers (by file and line)

### README.md
| Line | Content |
|------|---------|
| 241 | Team table — Mohamed Soliman role, areas, commits/PRs |
| 242 | Team table — Ahmed Ebrahem role, areas, commits/PRs |
| 243 | Team table — Mahmoud Emad role, areas, commits/PRs |
| 244 | Team table — Kareem Mahmoud role, areas, commits/PRs |
| 245 | Team table — 5th member name, ID, role, areas, commits/PRs |
| 246 | Team table — 6th member name, ID, role, areas, commits/PRs |

### docs/DEPLOYMENT.md
| Line | Content |
|------|---------|
| 109 | Verification (a) healthz output |
| 121 | Verification (b) no-token 401 output |
| 143 | Verification (c) valid read token initialize / tools/list output |
| 157 | Verification (d) read-token write-tool rejection output |
| 186 | Verification (e) write set/list/delete output |
| 197 | Verification (f) ports 8000/8001 closed output |
| 210 | Verification (g) blocked paths 403 output |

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

### docs/evidence/MCP-AUTH.md
| Line | Content |
|------|---------|
| 6 | Date/time of test |
| 14–20 | Actual results for checks a–g |
| 28 | Screenshot filenames |
| 32 | Overall pass/fail |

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

---

**Total `TODO(Mohamed)` lines outside this file: 60** (across 10 files)

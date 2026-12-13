# Demo Runbook — PUBG Oracle: Learner Lab pre-flight, vertical slice, MCP & AI Agent video

> Part C (the 8 video beats, 5–8 minutes) was recorded on 5 December 2026. Part B's create-and-retrieve calls ran locally on 13 December 2026 (`docs/evidence/milestone-b-local-slice.txt`) and the same tool calls ran on EC2 on 4 December 2026 (`docs/aws-evidence/postgres/07-mcp-write-to-postgres.md`).
>
> **Before any live demo, do Part A, then Part B. The video beats (Part C) assume both.**

## Part A — Learner Lab pre-flight (every session)

The Learner Lab stops the instance when a session ends, and a restarted instance gets a **new public IP**. Nothing below works until these steps are done.

1. **Start the lab:** Learner Lab → *Start Lab*, wait for the green dot. Copy the new credentials from *AWS Details* into `~/.aws/credentials` (they expire with the session; an old copy returns `ExpiredToken`).
2. **Start the instance and read its new IP:**
   ```bash
   aws ec2 start-instances --instance-ids i-0a52583fd325b9e87   # no-op if already running
   aws ec2 wait instance-running --instance-ids i-0a52583fd325b9e87
   aws ec2 describe-instances --instance-ids i-0a52583fd325b9e87 \
     --query 'Reservations[0].Instances[0].[State.Name,PublicIpAddress]' --output text
   ```
3. **Update DuckDNS** (needs the owner's DuckDNS account): set `pubgoracle` (no hyphen) to the new IP on duckdns.org, then check it:
   ```bash
   nslookup pubgoracle.duckdns.org        # must print the IP from step 2
   ```
   Until it propagates, pin the domain to the new IP: `curl --resolve pubgoracle.duckdns.org:443:<new-ip> https://pubgoracle.duckdns.org/healthz`.
4. **SSH rule:** if your own public IP changed (`curl -s https://checkip.amazonaws.com`), add it as a `/32` on port 22 of `sg-0a3c55542b8ad80a4` (console or `aws ec2 authorize-security-group-ingress`). Otherwise `ssh` times out.
5. **Stack health** (the containers start on boot, `restart: unless-stopped`):
   ```bash
   ssh -i ~/.ssh/pubg-oracle-key.pem ec2-user@<new-ip> \
     'cd ~/pubg-oracle && swapon --show && docker compose -f docker-compose.yml -f compose.aws.yaml ps'
   curl -s https://pubgoracle.duckdns.org/healthz      # {"status":"ok"}
   ```
   `db`, `api`, `mcp` and `scheduler` must show `(healthy)`. `bot` restarts unless real Telegram keys are set.

## Part B — Vertical slice: create a record through the API, then retrieve it

The request goes client → Caddy (443) → `mcp` (Bearer token) → `api` (`/user/rules`) → PostgreSQL. Use a **write** token exported as `MCP_TOKEN` (never echo it on camera).

```bash
H=https://pubgoracle.duckdns.org/mcp
A=(-H "Authorization: Bearer $MCP_TOKEN" -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream")

# 0. rejected without a token
curl -s -o /dev/null -w "%{http_code}\n" -X POST $H -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'   # 401

# 1. CREATE
curl -s -X POST $H "${A[@]}" -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"set_alert_rule","arguments":{"name":"Demo rule","item_keyword":"glacier","max_price_egp":7500}}}'
#    expect: "status":"created", "rule":{"id":<n>,"user_id":"<token user>",...}

# 2. RETRIEVE
curl -s -X POST $H "${A[@]}" -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"list_my_alert_rules","arguments":{}}}'
#    expect: "count":1 or more, the rule from step 1 in "rules"

# 3. (optional) the row in PostgreSQL, on the instance
ssh -i ~/.ssh/pubg-oracle-key.pem ec2-user@<new-ip> 'cd ~/pubg-oracle && docker compose -f docker-compose.yml -f compose.aws.yaml exec -T db \
  sh -c "psql -U \$POSTGRES_USER -d \$POSTGRES_DB -c \"select id,user_id,name,max_price_egp from user_alert_rules\""'

# 4. clean up the demo row
curl -s -X POST $H "${A[@]}" -d '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"delete_alert_rule","arguments":{"rule_id":<n>}}}'
```

**Without AWS** (no lab session): `bash scripts/evidence/local_vertical_slice.sh` runs the same create-and-retrieve on a local `db` + `api` + `mcp` stack with throwaway secrets and removes it afterwards. Output of 13 December 2026: `docs/evidence/milestone-b-local-slice.txt`.

---

## Part C — Demo video beats

Before recording: have `READ_TOKEN`, `MCP_AGENT_TOKEN` (`write`) and `MCP_TOKEN` exported (never echo raw tokens on camera); confirm the Claude connector and Codex (`codex mcp add pubgoracle ...`) point at `https://pubgoracle.duckdns.org/mcp`; open `https://pubgoracle.duckdns.org` and `docs/architecture.png` for Beat 1.

## Beat 1 — Live Deployed App & Architecture Diagram (~45 s)

- **Since 10 December 2026, `POST /evaluate` needs a Telegram sign-in or a service token; an anonymous browser evaluation now returns 401.** Open the dashboard from the Telegram bot, or show the evaluation through MCP (`evaluate_listing`) instead.
- **Action / Click:** Open `https://pubgoracle.duckdns.org` in Edge, evaluate a real PUBG listing on the deployed dashboard so the live HTTPS frontend + API response are visible, then switch to `docs/architecture.png` fullscreen.
- **What to show & say:** First confirm the live deployed web application answering at `https://pubgoracle.duckdns.org`, then point left-to-right on the diagram at **AI clients (Claude, Codex, in-app agent) → IGW → Caddy (`:443` Let's Encrypt HTTPS, `403` on `/internal`, `/user`, `/rules`, `/mlops/retrain`) → `mcp :8001` (inside the red dashed `Token boundary (Bearer SHA-256)` box, zero DB access) → `api :8000` (`INTERNAL_TOKEN` + `X-User-Id`) → `db :5432` (PostgreSQL 16 on EBS, no public port) → S3 backups**.

---

## Beat 2 — MCP `tools/list` Over Live HTTPS (~40 s)

- **Command (1080p readable):**
  ```bash
  curl -sS -X POST https://pubgoracle.duckdns.org/mcp \
    -H "Authorization: Bearer $READ_TOKEN" \
    -H "Content-Type: application/json" \
    -H "Accept: application/json, text/event-stream" \
    -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' | head -c 900
  ```
- **What must appear on screen:** SSE `event: message` JSON showing the 7 tools (`evaluate_listing`, `get_market_summary`, `get_item_price`, `list_recent_deals`, `list_my_alert_rules`, `set_alert_rule`, `delete_alert_rule`), typed schemas, and `readOnlyHint` annotations (`true` vs `false`).

---

## Beat 3 — Rejection #1: Missing Token → HTTP `401` (~30 s)

- **Command:**
  ```bash
  curl -i -sS -X POST https://pubgoracle.duckdns.org/mcp \
    -H "Content-Type: application/json" \
    -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'
  ```
- **What must appear on screen:**
  `HTTP/1.1 401 Unauthorized` and JSON body `{"error":"unauthorized","detail":"Valid Bearer token required"}`.

---

## Beat 4 — Rejection #2: Wrong / Garbage Token → HTTP `401` (~30 s)

- **Command:**
  ```bash
  curl -i -sS -X POST https://pubgoracle.duckdns.org/mcp \
    -H "Authorization: Bearer wrong-token-demo" \
    -H "Content-Type: application/json" \
    -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'
  ```
- **What must appear on screen:**
  `HTTP/1.1 401 Unauthorized` and JSON body `{"error":"unauthorized","detail":"Valid Bearer token required"}` (and optionally show the `read` token calling `set_alert_rule` returning `"isError":true` `Forbidden`).

---

## Beat 5 — In-App Agent: Tool Discovery + Read Task (~60 s)

- **Command (Groq `openai/gpt-oss-20b` → `https://pubgoracle.duckdns.org/mcp`):**
  ```bash
  python -m agent "Evaluate 'level 75 glacier m416 max mummy asking 9500 EGP', list the 5 most recent deals, and check my alert rules."
  ```
- **What must appear on screen:**
  1. `[agent] Discovered 7 MCP tools: evaluate_listing, ...`
  2. `[step 1/8]` `evaluate_listing` → `[OK]`
  3. `[step 2/8]` `list_recent_deals` → `[OK]`
  4. `[step 3/8]` `list_my_alert_rules` → `[OK]`
  5. `[agent] Final answer:` summarizing fair value and alert rules.

---

## Beat 6 — In-App Agent: Create/Update Task (`--demo`) (~60 s)

- **Command:**
  ```bash
  python -m agent --demo
  ```
- **What must appear on screen:**
  1. `[agent] Discovered 7 MCP tools: ...`
  2. `[step 1/8] Tool call: evaluate_listing(...)` → `[OK]`
  3. `[step 2/8] Tool call: set_alert_rule(...)` → `[OK]` (`{"status": "created", "rule": {"id": ..., "name": "Glacier Watch", ...}}`)
  4. `[agent] Final answer:` confirming valuation + newly persisted PostgreSQL alert rule.

---

## Beat 7 — Claude Code CLI Calling Tools (~50 s)

- **Primary path (Claude Code CLI):** Run `claude mcp list` (confirming `pubgoracle: https://pubgoracle.duckdns.org/mcp (HTTP) - ✓ Connected`, token stored out of sight in `~/.claude.json` at `user` scope), then prompt Claude Code:
  > `Using the pubgoracle MCP tools, evaluate 'level 75 glacier m416 max mummy asking 9500 EGP', list recent deals, check my alert rules, and compare against the item price.`
- **Alternative path (`claude.ai` Custom Connector):** Open a new Claude chat with `pubgoracle` enabled (`Customize → Connectors → + Add → Add custom connector`, token hidden) and run the same prompt.
- **What must appear on screen:** `claude mcp list` showing `pubgoracle` connected, Claude invoking `evaluate_listing`, `list_recent_deals`, and `list_my_alert_rules` over `https://pubgoracle.duckdns.org/mcp`, and the multi-step comparison answer.

---

## Beat 8 — Codex Calling Tools (~50 s)

- **Command & Prompt:** Show `~/.codex/config.toml` (`bearer_token_env_var = "MCP_TOKEN"`, no raw token), run `codex mcp list` / `codex` `/mcp` to show `pubgoracle` + its 7 tools, then ask:
  > `Use pubgoracle to check my alert rules and evaluate 'level 75 glacier m416 max mummy asking 9500 EGP'.`
- **What must appear on screen:** `pubgoracle` tool list and Codex tool-call output from `list_my_alert_rules` / `evaluate_listing`.

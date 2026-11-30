# Deployment Runbook — PUBG Oracle on EC2 + Caddy HTTPS

> Copy-pasteable steps for deploying to an AWS EC2 instance with a real domain and Let's Encrypt TLS.

## Prerequisites

- An AWS Academy Learner Lab (or any AWS account with EC2/EBS/S3).
- A domain or free subdomain (e.g. DuckDNS) you can point to the EC2 public IP.
- SSH key pair already created in the AWS Console.

---

## 1. DNS A Record

Point your domain (e.g. `pubg-oracle.duckdns.org`) to the EC2 instance's **current** public IPv4 address.

> **Learner Lab note:** the public IP changes on every instance/lab restart. Update the A record each time.

## 2. Security Group — Inbound Rules

In **AWS Console → EC2 → Security Groups → Edit inbound rules**:

| Type  | Port | Source        | Purpose                                |
|-------|------|---------------|----------------------------------------|
| HTTP  | 80   | 0.0.0.0/0     | Let's Encrypt ACME HTTP-01 challenge   |
| HTTPS | 443  | 0.0.0.0/0     | Caddy TLS termination + all traffic    |
| SSH   | 22   | *your-IP*/32  | Admin SSH access only                  |

**Do NOT open ports 8000 or 8001.** The `api` and `mcp` services use Docker `expose` only and are unreachable from the internet.

## 3. Install Docker + Compose

```bash
# Amazon Linux 2023
sudo dnf install -y docker git
sudo systemctl enable --now docker
sudo usermod -aG docker ec2-user
# Log out and back in (or run `newgrp docker`) for group change

# Install Docker Compose v2 CLI plugin (`docker compose`)
sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -SL "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
docker compose version
```

## 4. Clone and Configure

```bash
git clone https://github.com/xchan404/pubg-oracle.git && cd pubg-oracle
cp .env.example .env
```

Edit `.env` and set at minimum:

```
DOMAIN=your-subdomain.duckdns.org
INTERNAL_TOKEN=<a-strong-random-string>
ADMIN_DASHBOARD_TOKEN=<a-strong-random-string>
API_ID=<your-telegram-api-id>
API_HASH=<your-telegram-api-hash>
BOT_TOKEN=<your-bot-token>
MY_CHAT_ID=<your-chat-id>
```

Generate MCP tokens:

```bash
python3 scripts/create_mcp_token.py --user owner --role write --env-only
# Copy the printed MCP_TOKENS_JSON and MCP_AGENT_TOKEN values into .env
```

## 5. Prepare EBS Data Volume (first deploy only)

```bash
sudo mkdir -p /mnt/pubg-data/{models,data,sessions}
sudo chown -R 1000:1000 /mnt/pubg-data
bash scripts/aws/seed_models.sh   # seed pre-trained models
```

## 6. Start the Stack

If you prepared the EBS volume in step 5, include `compose.aws.yaml`:

```bash
docker compose -f docker-compose.yml -f compose.aws.yaml up -d --build
docker compose -f docker-compose.yml -f compose.aws.yaml ps
```

(Without EBS, use default named Docker volumes: `docker compose up -d --build` and `docker compose ps`.)

All five services (`api`, `bot`, `scheduler`, `mcp`, `caddy`) should start; `api`, `scheduler`, `mcp`, and `caddy` show **Up (healthy)** (note: `bot` requires valid Telegram credentials to stay healthy).

---

## Verification Checks

Run each of the following from your **local machine** (not the EC2 instance) and paste the real output into [docs/evidence/MCP-AUTH.md](evidence/MCP-AUTH.md).

### (a) Health check

```bash
curl -i https://<DOMAIN>/healthz
```

**Expected:** `HTTP/2 200` with `{"status":"ok"}`.

Result: **TODO(Mohamed): paste real output / screenshot filename**

### (b) MCP without token → 401

```bash
curl -i -s -X POST https://<DOMAIN>/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'
```

**Expected:** `HTTP/2 401` with `{"error":"unauthorized","detail":"Valid Bearer token required"}`.

Result: **TODO(Mohamed): paste real output**

### (c) MCP with valid read token → initialize & list tools work

```bash
# Initialize
curl -i -s -X POST https://<DOMAIN>/mcp \
  -H "Authorization: Bearer <READ_TOKEN>" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"0.1"}}}'

# List tools
curl -i -s -X POST https://<DOMAIN>/mcp \
  -H "Authorization: Bearer <READ_TOKEN>" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'
```

**Expected:** `HTTP/2 200` SSE responses (`event: message`) containing `serverInfo` for `initialize` and the 7 tools for `tools/list`.

Result: **TODO(Mohamed): paste real output**

### (d) Read token calling write tool → rejected

```bash
curl -i -s -X POST https://<DOMAIN>/mcp \
  -H "Authorization: Bearer <READ_TOKEN>" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"set_alert_rule","arguments":{"name":"test","max_price_egp":5000}}}'
```

**Expected:** Tool result with `"isError":true` and message `Forbidden: user '...' has role 'read'; 'write' role required`.

Result: **TODO(Mohamed): paste real output**

### (e) Write token: set → list → delete alert rule

```bash
# Create a rule
curl -s -X POST https://<DOMAIN>/mcp \
  -H "Authorization: Bearer <WRITE_TOKEN>" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"set_alert_rule","arguments":{"name":"deploy-test","max_price_egp":5000,"item_keyword":"glacier","min_profit_egp":200,"enabled":true}}}'

# List rules (should show the newly created rule)
curl -s -X POST https://<DOMAIN>/mcp \
  -H "Authorization: Bearer <WRITE_TOKEN>" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"list_my_alert_rules","arguments":{}}}'

# Delete the rule (use the rule_id from the create response)
curl -s -X POST https://<DOMAIN>/mcp \
  -H "Authorization: Bearer <WRITE_TOKEN>" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"delete_alert_rule","arguments":{"rule_id":<RULE_ID>}}}'
```

**Expected:** Create returns `{"status":"created",...}`, list shows the rule, delete returns success.

Result: **TODO(Mohamed): paste real output for each**

### (f) Ports 8000 and 8001 closed from outside

```bash
nc -zv <EC2_PUBLIC_IP> 8000
nc -zv <EC2_PUBLIC_IP> 8001
```

**Expected:** Connection refused or timed out (not open).

Result: **TODO(Mohamed): paste real output**

### (g) Blocked internal routes → 403

```bash
curl -i https://<DOMAIN>/rules
curl -i https://<DOMAIN>/user/someone/rules
curl -i https://<DOMAIN>/internal/anything
curl -i -X POST https://<DOMAIN>/mlops/retrain
```

**Expected:** `HTTP/2 403` for each.

Result: **TODO(Mohamed): paste real output**

---

## Troubleshooting

| Problem | Likely Cause | Fix |
|---------|-------------|-----|
| **TLS certificate not issued** | Port 80 blocked in SG, or DNS not pointing to EC2 IP | Open TCP 80 in SG; verify `dig +short <DOMAIN>` returns the EC2 public IP; check `docker compose logs caddy` for ACME errors |
| **DNS not propagated** | A record just changed | Wait 2–5 min (DuckDNS is usually fast); verify with `nslookup <DOMAIN>` |
| **MCP healthcheck failing** | `api` not healthy yet, or `INTERNAL_TOKEN` mismatch | Run `docker compose logs mcp`; verify `api` is healthy first (`docker compose ps`); check `INTERNAL_TOKEN` matches between `api` and `mcp` in `.env` |
| **502 Bad Gateway on /mcp** | `mcp` container crashed or not yet started | `docker compose logs mcp`; check Python import errors; ensure `mcp==2.3.0` is in `requirements.txt` |
| **Public IP changed after lab restart** | Learner Lab restarted | Update DNS A record; update SSH `/32` SG rule; `docker compose up -d` |

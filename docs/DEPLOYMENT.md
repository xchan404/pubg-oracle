# Deployment Runbook — PUBG Oracle on EC2 + Caddy HTTPS

> Copy-pasteable procedure verified live on AWS EC2 (`i-0a52583fd325b9e87`, `3.88.249.194`) with `pubgoracle.duckdns.org` and Let's Encrypt TLS on 2026-11-30.
> Updated 2026-12-04 for the PostgreSQL `db` service (verified live on `44.205.251.244`; evidence in [aws-evidence/postgres/](aws-evidence/postgres/README.md)). The public IP changes after every lab restart: update DNS first.

## Prerequisites

- An AWS Academy Learner Lab (or AWS account with EC2/EBS/S3).
- A domain or free subdomain (e.g. `pubgoracle.duckdns.org`) pointing to the EC2 public IP.
- SSH key pair (`~/.ssh/pubg-oracle-key.pem`).

---

## 1. DNS A Record

Point your domain (e.g. `pubgoracle.duckdns.org`) to the EC2 instance's current public IPv4 address (`<EC2-public-IP>`; it was `3.88.249.194` on 2026-11-30, `44.205.251.244` and then `32.202.17.167` on 2026-12-04 — it changes after every stop/start). Verify propagation:

```bash
dig +short pubgoracle.duckdns.org
```

> **Learner Lab note:** the public IP changes on every stop/start or lab restart. Update the `A` record each time.

## 2. Security Group — Inbound Rules

In **AWS Console → EC2 → Security Groups** (`sg-0a3c55542b8ad80a4` / `pubg-oracle-sg`):

| Type  | Port | Source        | Purpose                                |
|-------|------|---------------|----------------------------------------|
| HTTP  | 80   | `0.0.0.0/0`   | Let's Encrypt ACME HTTP-01 challenge   |
| HTTPS | 443  | `0.0.0.0/0`   | Caddy TLS termination + all traffic    |
| SSH   | 22   | `<your-IP>/32`| Admin SSH access only                  |

Ensure TCP `8000` and `8001` are **not** present in inbound rules (`api` and `mcp` use Docker `expose` only).
See [aws-evidence/security-group.txt](aws-evidence/security-group.txt) for the exact before/after AWS CLI output.

## 3. Install Docker + Compose v2 Plugin (AL2023)

```bash
sudo dnf install -y docker git
sudo systemctl enable --now docker
sudo usermod -aG docker ec2-user
# Log out and back in for group change

sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -SL "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
docker compose version
```

## 4. Clone / Pull and Configure `.env`

```bash
git clone https://github.com/xchan404/pubg-oracle.git && cd pubg-oracle
# Or if already cloned: git pull origin main
cp .env.example .env
```

Set required values in `.env` (generate strong random secrets with `openssl rand -hex 32`):

```ini
DOMAIN=pubgoracle.duckdns.org
ALLOWED_ORIGINS=https://pubgoracle.duckdns.org
INTERNAL_TOKEN=<openssl-rand-hex-32>
ADMIN_DASHBOARD_TOKEN=<openssl-rand-hex-32>
API_ID=<your-telegram-api-id>
API_HASH=<your-telegram-api-hash>
BOT_TOKEN=<your-bot-token>
MY_CHAT_ID=<your-chat-id>
```

Generate hashed MCP tokens (`read` and `write`):

```bash
python3 scripts/create_mcp_token.py --user reader --role read --env-only   # on the host: the stack is not running yet
python3 scripts/create_mcp_token.py --user owner --role write --env-only
# Copy the merged JSON list into MCP_TOKENS_JSON in .env and put one write token in MCP_AGENT_TOKEN
```

## 5. Prepare EBS Volume + Swap (`t3.micro` 1 GiB RAM)

First-time EBS setup (`/mnt/pubg-data`):

```bash
sudo mkdir -p /mnt/pubg-data/{models,data,sessions}
sudo chown -R 1000:1000 /mnt/pubg-data/{models,data,sessions}   # never /mnt/pubg-data/postgres (uid 999)
bash scripts/aws/seed_models.sh
```

On a `t3.micro` (913 MiB RAM, 8 GiB `/` root volume), add a `1.5 GiB` swapfile so Python ML image builds (`xgboost`/`lightgbm`/`catboost`) do not OOM-wedge SSH:

```bash
sudo dd if=/dev/zero of=/swapfile bs=1M count=1536 status=none
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab   # keep swap after reboots / lab restarts
swapon --show
```

The swap must stay on at runtime too: with PostgreSQL added, the running stack used 427 MiB RAM **plus** 391 MiB swap (2026-12-04 13:44 UTC, [evidence](aws-evidence/postgres/11-t2-logs-sqlite-recheck.md)). Without the `/etc/fstab` line the swapfile is off after a lab restart, and starting all six containers made the instance stop answering SSH (fixed with `aws ec2 reboot-instances` + `swapon`).

PostgreSQL data directory and `.env` keys (one-time, idempotent):

```bash
bash scripts/aws/deploy_postgres.sh   # /mnt/pubg-data/postgres 999:999 mode 700, /mnt/pubg-data/backups,
                                     # POSTGRES_USER/DB/PASSWORD (password generated, never printed), S3_BUCKET
```

## 6. Build Sequentially & Start the Stack

Build `api` first so `bot`, `scheduler`, and `mcp` reuse its BuildKit layer cache without running 4 parallel builds in 1 GiB RAM:

```bash
docker compose -f docker-compose.yml -f compose.aws.yaml build api
docker compose -f docker-compose.yml -f compose.aws.yaml build bot scheduler mcp
docker compose -f docker-compose.yml -f compose.aws.yaml pull caddy db
docker compose -f docker-compose.yml -f compose.aws.yaml up -d --no-build
docker compose -f docker-compose.yml -f compose.aws.yaml ps
```

**Rebuild on an existing instance (root disk is 8 GiB):** the app image is about 2 GB and a change to `requirements.txt` rebuilds the 1.9 GB pip layer, which does not fit next to the old image. Stop and remove the app containers and images first (the site is down until `up` finishes; about 10 minutes on 2026-12-04):

```bash
C="docker compose -f docker-compose.yml -f compose.aws.yaml"
$C stop api bot scheduler mcp && $C rm -f api bot scheduler mcp
docker rmi pubg-oracle-api pubg-oracle-bot pubg-oracle-scheduler pubg-oracle-mcp
docker builder prune -f
$C build api && $C build bot scheduler mcp
$C up -d --no-build
```

First start on PostgreSQL after the SQLite era: migrate the data once (see the README, "Migrating the SQLite data").

`db`, `api`, `mcp`, and `scheduler` show **Up (healthy)** (`db` lists `5432/tcp` with no host mapping) and `caddy` is **Up** on `80`/`443` (`bot` restarts until real Telegram `API_ID`/`BOT_TOKEN` are placed in `.env`). See [aws-evidence/deploy.txt](aws-evidence/deploy.txt).

---

## Verification Checks (Verified Live on `pubgoracle.duckdns.org`)

Run from an external machine:

### (a) Health check

```bash
curl -i https://pubgoracle.duckdns.org/healthz
```

**Expected / Observed:** `HTTP/1.1 200 OK` (`Via: 1.1 Caddy`) with `{"status":"ok"}`. Evidence: [healthz.txt](aws-evidence/healthz.txt).

### (b) MCP without token → 401

```bash
curl -i -s -X POST https://pubgoracle.duckdns.org/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'
```

**Expected / Observed:** `HTTP/1.1 401 Unauthorized` with `{"error":"unauthorized","detail":"Valid Bearer token required"}`. Evidence: [mcp-no-token.txt](aws-evidence/mcp-no-token.txt).

### (c) MCP with valid read token → `initialize` & `tools/list`

```bash
curl -i -s -X POST https://pubgoracle.duckdns.org/mcp \
  -H "Authorization: Bearer <READ_TOKEN>" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"verify-curl","version":"1.0"}}}'

curl -i -s -X POST https://pubgoracle.duckdns.org/mcp \
  -H "Authorization: Bearer <READ_TOKEN>" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'
```

**Expected / Observed:** `HTTP/2 200` SSE (`text/event-stream`), `serverInfo.name: "pubg-oracle"`, and all 7 tools listed. Evidence: [mcp-list-tools.txt](aws-evidence/mcp-list-tools.txt).

### (d) Read token calling write tool → rejected

```bash
curl -i -s -X POST https://pubgoracle.duckdns.org/mcp \
  -H "Authorization: Bearer <READ_TOKEN>" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"set_alert_rule","arguments":{"name":"should-fail","max_price_egp":5000}}}'
```

**Expected / Observed:** `"isError":true` with `Forbidden: user 'live-reader' has role 'read'; 'write' role required`. Evidence: [mcp-read-write-deny.txt](aws-evidence/mcp-read-write-deny.txt).

### (e) Write token: `set_alert_rule` → `list_my_alert_rules` → `delete_alert_rule`

```bash
curl -s -X POST https://pubgoracle.duckdns.org/mcp \
  -H "Authorization: Bearer <WRITE_TOKEN>" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"set_alert_rule","arguments":{"name":"verify-rule","max_price_egp":8500,"item_keyword":"glacier","min_profit_egp":300,"enabled":true}}}'

curl -s -X POST https://pubgoracle.duckdns.org/mcp \
  -H "Authorization: Bearer <WRITE_TOKEN>" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"list_my_alert_rules","arguments":{}}}'

curl -s -X POST https://pubgoracle.duckdns.org/mcp \
  -H "Authorization: Bearer <WRITE_TOKEN>" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"delete_alert_rule","arguments":{"rule_id":1}}}'
```

**Expected / Observed:** Created rule `id: 1`, listed `"count": 1`, deleted `"status": "deleted"`. Evidence: [mcp-write-lifecycle.txt](aws-evidence/mcp-write-lifecycle.txt).

### (f) Ports 8000 and 8001 closed from outside

```powershell
# <EC2-public-IP>: 3.88.249.194 on 2026-11-30 (output below); 5432 added for the PostgreSQL design
Test-NetConnection -ComputerName <EC2-public-IP> -Port 8000
Test-NetConnection -ComputerName <EC2-public-IP> -Port 8001
Test-NetConnection -ComputerName <EC2-public-IP> -Port 5432
curl.exe -i -m 5 http://<EC2-public-IP>:8000/healthz
curl.exe -i -m 5 http://<EC2-public-IP>:8001/healthz
```

**Expected / Observed:** `TcpTestSucceeded: False` for both ports; `curl` timed out after 5 s. Evidence: [ports-closed.txt](aws-evidence/ports-closed.txt).

### (g) Blocked internal routes → 403

```bash
curl -i https://pubgoracle.duckdns.org/rules
curl -i https://pubgoracle.duckdns.org/user
curl -i https://pubgoracle.duckdns.org/user/someone/rules
curl -i https://pubgoracle.duckdns.org/internal
curl -i https://pubgoracle.duckdns.org/internal/anything
curl -i -X POST https://pubgoracle.duckdns.org/mlops/retrain
```

**Expected / Observed:** `HTTP/1.1 403 Forbidden` (`Server: Caddy`) for all six requests. Evidence: [caddy-403.txt](aws-evidence/caddy-403.txt).

---

## Troubleshooting (Including Real Issues Hit During Deployment)

| Problem | Likely Cause | Fix |
|---------|-------------|-----|
| **SSH `Connection timed out during banner exchange` during build** | Parallel 4-service ML Docker build exhausted `t3.micro` 913 MiB RAM (0 swap) and `/` disk hit 91% | Reboot instance if wedged, run `docker image prune -af && docker builder prune -af`, add a 1.5 GiB `/swapfile`, and build `api` sequentially before `bot`/`scheduler`/`mcp` |
| **Caddy returned 200/404 instead of 403 on `/rules` and `/mlops/retrain`** | In Caddy v2 directive order, catch-all `handle` executes before bare `respond @internal_only 403` | Wrap `@internal_only` inside `handle @internal_only { respond 403 }` before `handle /mcp*` and catch-all `handle`; reload Caddy |
| **TLS certificate not issued** | Port 80 blocked in SG or DNS `A` record not pointing to EC2 IP | Open TCP `80` from `0.0.0.0/0`; check `dig +short pubgoracle.duckdns.org` and `docker compose logs caddy` |
| **`bot` service restarting** | Placeholder `API_ID=your_api_id_here` / `BOT_TOKEN` in `.env` | Supply real Telegram credentials in `.env` and run `docker compose up -d bot` |
| **MCP healthcheck failing** | `api` not healthy yet or `INTERNAL_TOKEN` mismatch | Check `docker compose logs mcp`; ensure `api` is healthy and `.env` has matching `INTERNAL_TOKEN` |

# PUBG Oracle — AI Account Valuation & Market Intelligence

PUBG Oracle evaluates PUBG Mobile account listings scraped from Telegram channels and returns a fair price, an expected range, and a security/transferability report. It combines an Arabic NLP parser, an XGBoost/CatBoost/LightGBM ensemble, conformal intervals, and a market-intelligence layer (item index, repost analytics, channel trust). A FastAPI backend serves a web dashboard, a Telegram bot, and an admin panel.

**Proposal:** CSE363 — Cloud Computing project, final architecture (Milestone B multi-container core + AWS EC2/EBS/S3 + Caddy HTTPS reverse proxy + authenticated Streamable HTTP MCP server + in-app AI agent).

## Architecture

![PUBG Oracle Final Architecture](docs/architecture.png)

Source diagram: [docs/architecture.svg](docs/architecture.svg).

```
Internet --443 (TLS)--> caddy (HTTPS, $DOMAIN) --internal--> mcp (:8001, /mcp) --internal HTTP--> api (:8000)
Clients (Claude, Codex, in-app AI agent) --------Bearer <token>--------^
Telegram <---> bot ---> api <--- scheduler ---> EBS (/mnt/pubg-data: SQLite, models) + S3
```

- **Public ports:** Only `443` (HTTPS) and `80` (ACME certificate challenge) are open to the internet, plus `22` (SSH) restricted to your IP. Ports `8000` (`api`) and `8001` (`mcp`) stay strictly on the internal Docker network and are **not** published in production.
- **Data & AI flow:** Telegram listings → scraper → SQLite + CSV/JSON → parser/NLP features → ensemble pricer → fair value + range + security report. Scheduler rebuilds the training dataset, checks drift, runs lifecycle, and syncs exports to S3. External AI clients (Claude, Codex) and the in-app AI agent connect over HTTPS `https://<domain>/mcp` using per-user Bearer tokens verified by `mcp_server`.

## Prerequisites

- Docker + Docker Compose
- AWS Academy Learner Lab (for EC2/EBS/S3 deployment)
- A domain or free subdomain (e.g. DuckDNS) pointing to the EC2 public IP (required for Caddy Let's Encrypt HTTPS on port 443 and remote MCP clients)
- Telegram API credentials (`API_ID`, `API_HASH` from https://my.telegram.org)
- Python 3.12 (for local dev and running `python -m pytest -q` / `scripts/create_mcp_token.py`)
- Optional LLM API key (`LLM_API_KEY` for OpenAI, Anthropic, Gemini, or an OpenAI-compatible provider) to run the in-app AI agent

## Local quickstart

### Option A — Local HTTP dev stack (for local testing ONLY; NOT for bonus demo)

```bash
cp .env.example .env
# Generate a local dev MCP token (hash printed for MCP_TOKENS_JSON):
python scripts/create_mcp_token.py --user dev --role write --env-only
# Put MCP_TOKENS_JSON and MCP_AGENT_TOKEN into .env, then start HTTP dev ports (127.0.0.1:8000 & 127.0.0.1:8001):
docker compose -f docker-compose.yml -f compose.dev.yaml up --build
```

Open the dashboard at http://localhost:8000 and test MCP locally at `http://127.0.0.1:8001/mcp` (HTTP dev profile only — remote connectors like Claude require HTTPS on port 443). Admin panel: http://localhost:8000/admin (token from `ADMIN_DASHBOARD_TOKEN`).

### Option B — Full HTTPS production stack (with Caddy + domain)

```bash
cp .env.example .env
# Set DOMAIN=your-subdomain.duckdns.org, MCP_TOKENS_JSON, INTERNAL_TOKEN, etc.
docker compose up -d --build
```

Run tests:

```bash
pip install -r requirements.txt
python -m pytest -q
```

## AWS deployment (EC2 + EBS + S3 + Caddy HTTPS)

1. Create a VPC with a public subnet (10.0.1.0/24, route to IGW) and a private subnet (10.0.2.0/24, no IGW route).
2. Configure Security Group `sg-0a3c55542b8ad80a4` in **AWS Console → EC2 → Security Groups → Inbound rules → Edit inbound rules**:
   - **Open TCP `443`** (`HTTPS`) from `0.0.0.0/0` (for Caddy TLS + remote MCP clients).
   - **Open TCP `80`** (`HTTP`) from `0.0.0.0/0` (for Let's Encrypt HTTP-01 challenge + HTTP→HTTPS redirect).
   - **Close / remove TCP `8000`** (and never open `8001`) so `api` and `mcp` are unreachable directly from the internet.
   - Keep **TCP `22`** (`SSH`) restricted to your own public IP (`/32`).
3. Launch an EC2 instance (Amazon Linux 2023 or Ubuntu) and attach the `LabInstanceProfile` IAM role.
4. Create a 10 GiB gp3 EBS volume in the same AZ, attach, format (`mkfs -t ext4`), mount at `/mnt/pubg-data`, add to `/etc/fstab`.
5. Create the S3 bucket with versioning ON and Block Public Access all ON.
6. Point your domain or free subdomain (e.g. DuckDNS) `A` record to the EC2 public IP. **Learner Lab note:** the EC2 public IP changes whenever the instance/lab restarts, so update your DNS `A` record (and SSH `/32` SG rule) after every restart.
7. Bootstrap the instance (Docker, Compose, clone repo). Before the first `up`, prepare the EBS mount and seed models:

```bash
sudo mkdir -p /mnt/pubg-data/{models,data,sessions}
sudo chown -R 1000:1000 /mnt/pubg-data
git clone https://github.com/xchan404/pubg-oracle.git && cd pubg-oracle
cp .env.example .env   # fill in real values locally, never commit
python3 scripts/create_mcp_token.py --user owner --role write --env-only
# Add DOMAIN, MCP_TOKENS_JSON, INTERNAL_TOKEN, and Telegram keys to .env
bash scripts/aws/seed_models.sh   # one-time: seed models into /mnt/pubg-data/models
docker compose -f docker-compose.yml -f compose.aws.yaml up -d --build
docker compose ps
curl -s https://$DOMAIN/healthz
```

## Configuration

| Variable | Purpose |
|---|---|
| `API_ID` / `API_HASH` | Telegram API credentials (read by config.py) |
| `TELEGRAM_SESSION_NAME` | Telethon session file name |
| `BOT_TOKEN` | Telegram bot token (bot + background jobs) |
| `MY_CHAT_ID` | Owner chat id for admin alerts and payment review |
| `VODAFONE_CASH_NUMBER` / `INSTAPAY_HANDLE` | Manual payment collection details |
| `MIN_PROFIT_THRESHOLD` | Minimum profit (EGP) for deal alerts |
| `TARGET_CHATS` | Comma-separated target chats for the bot |
| `INTERNAL_TOKEN` | Shared token for bot/MCP → API internal calls and `/user/*` scoping |
| `ADMIN_DASHBOARD_TOKEN` | Admin dashboard/API token (otherwise generated under `logs/`) |
| `SCHEDULER_INTERVAL_MINUTES` | Scheduler cadence (default 360) |
| `ALLOWED_ORIGINS` | CORS origins (comma-separated) |
| `S3_BUCKET` | S3 bucket name (empty disables S3) |
| `AWS_REGION` | AWS region (default us-east-1) |
| `DOMAIN` | Public domain / DuckDNS subdomain for Caddy HTTPS |
| `MCP_TOKENS_JSON` | JSON list of SHA-256 token hashes (`token_hash`, `user_id`, `role`) |
| `MCP_TOKENS_FILE` | Optional JSON file path for hashed MCP tokens |
| `MCP_URL` | Streamable HTTP endpoint (`https://<domain>/mcp` or `http://mcp:8001/mcp` in Docker) |
| `MCP_AGENT_TOKEN` | Per-user raw Bearer token used by `agent/` |
| `LLM_PROVIDER` | Agent LLM backend (`openai`, `anthropic`, `gemini`, `openai_compatible`, `groq`, `openrouter`, `ollama`, `local`) |
| `LLM_MODEL` | Model name for the agent |
| `LLM_API_KEY` | API key for the selected LLM provider |
| `LLM_BASE_URL` | Optional base URL for OpenAI-compatible endpoints (e.g. Groq, OpenRouter, Ollama) |

## Remote MCP Server & AI Agent

- **MCP Endpoint:** `https://<domain>/mcp` (Streamable HTTP, no stdio).
- **Authentication:** Every request to `/mcp` requires `Authorization: Bearer <token>`, verified with `hmac.compare_digest` against SHA-256 digests in `MCP_TOKENS_JSON` / `MCP_TOKENS_FILE`. Missing or invalid tokens return HTTP `401`.
- **Per-user scoping:** Each token maps to `(user_id, role)` (`"read"` or `"write"`). Tools never accept a `user_id` argument from the model; `user_id` is taken strictly from the verified token.

### Creating & storing tokens

Generate a random token (`secrets.token_urlsafe(32)`), print it **once**, and store only its SHA-256 hash:

```bash
python scripts/create_mcp_token.py --user alice --role write --label "claude-codex"
```

Example placeholder output (raw token is shown once; only its SHA-256 digest is stored in `data/mcp_tokens.json` or printed for `MCP_TOKENS_JSON`):

```text
=== PUBG Oracle MCP Token (SHOWN ONCE - SAVE NOW) ===
User ID : alice
Role    : write
Token   : <MCP_TOKEN>
SHA-256 : <SHA256_HEX>
Stored  : data/mcp_tokens.json

For .env (MCP_TOKENS_JSON):
MCP_TOKENS_JSON='[{"token_hash":"<SHA256_HEX>","user_id":"alice","role":"write","label":"claude-codex","created_at":"..."}]'
```

Never commit raw tokens or `.env`. Token hashes can live in `MCP_TOKENS_JSON` in `.env` or a dedicated gitignored `MCP_TOKENS_FILE`. The `mcp` container never mounts SQLite/app data volumes and communicates solely with `http://api:8000`.

### MCP Tools

| Tool | Mode (`readOnlyHint`) | Description | Input Schema |
|---|---|---|---|
| `evaluate_listing` | Read (`true`) | Evaluates a PUBG listing and returns fair price, range, verdict, and security report | `text: str (1..5000)`, `asking_price: float \| null (0..10M)` |
| `get_market_summary` | Read (`true`) | Returns market totals, average/median EGP prices, and channel breakdown | *(none)* |
| `get_item_price` | Read (`true`) | Returns hedonic price index uplift card for a canonical item ID | `item_id: str (^[a-zA-Z0-9_-]{1,80}$)` |
| `list_recent_deals` | Read (`true`) | Lists latest deals pushed to the live deals hub | `limit: int (1..50, default 10)` |
| `list_my_alert_rules` | Read (`true`) | Lists personal deal alert rules owned by the token's user | *(none — scoped by token)* |
| `set_alert_rule` | Write (`false`) | Creates or updates a personal deal alert rule (`write` role required) | `name: str (1..80)`, `max_price_egp: float (>0..10M)`, `item_keyword: str (<=120)`, `min_profit_egp: float (>=0..5M)`, `enabled: bool`, `rule_id: int \| null` |
| `delete_alert_rule` | Write (`false`) | Deletes a personal deal alert rule owned by the token's user (`write` role required) | `rule_id: int (>=1)` |

### In-App AI Agent (`python -m agent`)

The agent discovers tools dynamically via MCP `list_tools()`, converts schemas to the configured LLM provider format, treats all tool outputs as untrusted data (with truncation at 4000 chars), and executes up to 8 tool-calling steps:

```bash
export MCP_URL="https://<domain>/mcp"
export MCP_AGENT_TOKEN="<your-agent-write-token>"
export LLM_PROVIDER="openai"
export LLM_MODEL="gpt-4o-mini"
export LLM_API_KEY="<your-llm-key>"
python -m agent --demo
```

Or inside Docker Compose:

```bash
docker compose --profile agent run --rm agent --demo
```

### Connecting Claude (Custom Connector)

1. Open Claude → **Settings → Connectors → Add custom connector** (note: free Claude accounts allow **one** custom connector).
2. **Name:** `PUBG Oracle`
3. **Remote MCP server URL:** `https://<domain>/mcp` (must include `/mcp` over HTTPS on port 443; `localhost` does not work).
4. **Authentication:** Choose fixed header/credential (not OAuth) and add header:
   `Authorization` = `Bearer <token>`
5. Save and verify the 7 tools appear in Claude.

### Connecting Codex CLI

Export your token in your shell (never write raw tokens into `config.toml`):

```bash
export PUBG_ORACLE_MCP_TOKEN="your-token-here"
```

Add to `~/.codex/config.toml`:

```toml
[mcp_servers.pubg_oracle]
url = "https://<domain>/mcp"
bearer_token_env_var = "PUBG_ORACLE_MCP_TOKEN"
```

Then run `/mcp` in Codex to confirm `pubg_oracle` and its tools are listed.

## Testing

Run `python -m pytest -q` — **221 tests passed** (211 core + 10 MCP/auth/scoping/agent, verified on Python 3.12, 12.25 s). Test evidence T1–T8 lives in [docs/aws-evidence/](docs/aws-evidence/README.md) (AWS console/CLI outputs). Bonus demo shot list is in [docs/demo-script.md](docs/demo-script.md), recording checklist in [docs/DEMO-CHECKLIST.md](docs/DEMO-CHECKLIST.md), and verification status is tracked in [docs/bonus-checklist.md](docs/bonus-checklist.md). The deployment runbook is at [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Troubleshooting

- **FloodWait:** Telegram rate limits; the scraper sleeps and resumes automatically.
- **Model not loaded:** ensure `models/*.pkl` exist; retrain via `/api/admin/retrain` (authenticated) or run `ml/train.py`.
- **Lab session reset / new public IP:** re-run EC2 bootstrap if needed, update your DNS `A` record (`<domain>` → new EC2 IP), update SSH `/32` SG rule, and update `ALLOWED_ORIGINS`.
- **MCP / Caddy TLS fails or Claude rejects URL:** port `443` (and `80` for ACME) must be open in the EC2 Security Group, the domain must resolve to the EC2 IP with a valid HTTPS certificate, and `localhost` cannot be used for Claude's remote connector.
- **HTTP 401 on `/mcp`:** `Authorization: Bearer <token>` is missing, malformed, or does not match any SHA-256 entry in `MCP_TOKENS_JSON` / `MCP_TOKENS_FILE`.
- **Disk full on EBS:** extend the volume or clean `data/` exports.

## Teardown / cleanup

1. `docker compose down`
2. Terminate the EC2 instance.
3. Delete the EBS volume and snapshots.
4. Empty and delete the S3 bucket.
5. Verify lab credit stopped moving.

## Remaining limitations and technical risks

| Limitation / Risk | Mitigation / Status |
|---|---|
| API on port 8000 plain HTTP open to internet (Milestone B) | Mitigated: port 8000 is removed from public compose (`docker-compose.yml`); Caddy terminates TLS on port 443 |
| `/evaluate` and `/mlops/retrain` have no built-in auth/rate limit | Partially mitigated: `api` is internal-only and Caddy blocks `/mlops/retrain`, `/user/*`, `/internal/*`, `/rules*` (403); `/evaluate` stays open on HTTPS without rate limiting |
| AWS Academy Learner Lab: public IP changes on restart, sessions end (~4h), resources are not permanent | Mitigated by EBS persistence + S3 backups + bootstrap scripts; accepted as a lab constraint |
| Single EC2 `t3.micro`, single AZ (`us-east-1a`), no autoscaling or multi-region backup beyond S3 | Accepted for CSE363 project scope; automated S3 export sync + EBS snapshots provide recovery |
| SQLite on a single EBS volume with no database replication | Accepted for single-node scale; mitigated via periodic EBS snapshots and S3 export sync |
| Telegram bot requires real credentials (`API_ID`, `API_HASH`, `BOT_TOKEN`, `MY_CHAT_ID`); without them it restarts | Accepted; operator supplies real credentials in `.env` on the instance (never committed) |
| No dataset CSV uploaded by default, so scheduler and market endpoints can return empty data | Accepted; `/evaluate` still works with pre-trained `models/*.pkl`, and dataset populates as listings are scraped/evaluated |
| Model quality limits and distribution drift on evolving Arabic listing slang | Partially mitigated via conformal prediction intervals, PSI drift check in `/mlops/status`, and feedback-loop retraining |
| Internal `/user/*` API trusts `X-User-Id` supplied by the MCP server; with an empty `INTERNAL_TOKEN` the trust boundary is the Docker network | Set a strong `INTERNAL_TOKEN` in `.env`; Caddy blocks `/user/*` from the internet and neither `api` nor `mcp` publishes a port |

## Team and contributions

| Name | Student ID | Role | Main areas | Commits/PRs (link) |
|---|---|---|---|---|
| Mohamed Soliman | 23101462 | TODO(Mohamed): fill role | TODO(Mohamed): fill areas | TODO(Mohamed): commits/PRs link |
| Ahmed Ebrahem | 23102354 | TODO(Mohamed): fill role | TODO(Mohamed): fill areas | TODO(Mohamed): commits/PRs link |
| Mahmoud Emad | 23101474 | TODO(Mohamed): fill role | TODO(Mohamed): fill areas | TODO(Mohamed): commits/PRs link |
| Kareem Mahmoud | 22101408 | TODO(Mohamed): fill role | TODO(Mohamed): fill areas | TODO(Mohamed): commits/PRs link |
| TODO(Mohamed): name | TODO(Mohamed): ID | TODO(Mohamed): role | TODO(Mohamed): fill areas | TODO(Mohamed): commits/PRs link |
| TODO(Mohamed): name | TODO(Mohamed): ID | TODO(Mohamed): role | TODO(Mohamed): fill areas | TODO(Mohamed): commits/PRs link |

## Contribution log & AI assistance

- Initial repository commits were authored under `Mohamed Habib (xchan404)` and `oracle-dev`. See [docs/CONTRIBUTIONS.md](docs/CONTRIBUTIONS.md) for the full `git shortlog` breakdown.
- AI assistance (Cursor/Codex) was used for scaffolding, refactoring, and documentation; all code was reviewed and tested by the team. No credentials are committed.
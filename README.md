# PUBG Oracle — AI Account Valuation & Market Intelligence

PUBG Oracle evaluates PUBG Mobile account listings scraped from Telegram channels and returns a fair price, an expected range, and a security/transferability report. It combines an Arabic NLP parser, an XGBoost/CatBoost/LightGBM ensemble, conformal intervals, and a market-intelligence layer (item index, repost analytics, channel trust). A FastAPI backend serves a web dashboard, a Telegram bot, and an admin panel.

**Proposal:** CSE363 — Cloud Computing project, final architecture (Milestone B multi-container core + AWS EC2/EBS/S3 + Caddy HTTPS reverse proxy + authenticated Streamable HTTP MCP server + in-app AI agent).

**Separate submissions:** the Azure bonus is in [xchan404/pubg-oracle-azure](https://github.com/xchan404/pubg-oracle-azure); this repository is the CSE363 project plus the AI Agent & MCP bonus.

**Technical report:** [docs/technical-report.md](docs/technical-report.md) ([PDF](docs/technical-report.pdf)) · **Test matrix T1–T8:** [docs/evidence/test-matrix.md](docs/evidence/test-matrix.md) · **IAM matrix:** [docs/iam-permission-matrix.md](docs/iam-permission-matrix.md) · **Decisions:** [docs/decisions/](docs/decisions/README.md)

## Architecture

![PUBG Oracle Final Architecture](docs/architecture.png)

Source diagram: [docs/architecture.svg](docs/architecture.svg). How to read it: the big frame is the VPC; the green dashed frame is the public subnet with the security group (yellow band) and the EC2 instance (orange); the grey dashed frame inside EC2 is the Docker Compose network; the private subnet is shown empty at the bottom. Numbered arrows:

1–3. Users and AI clients reach Caddy over HTTPS 443 through the Internet Gateway (Caddy is the only container with published ports). 4. Caddy forwards `/mcp` to `mcp:8001`. 5. `mcp` calls `api:8000` with the token's user id. 6. Caddy forwards the dashboard and `/evaluate` to `api`. 7. `bot` pushes deals to `api`. 8. `bot` talks to Telegram (MTProto, out through the IGW). 9. `api`, `bot` and `scheduler` use SQL on `db:5432` inside the Compose network. 10. The `db` data directory is a bind mount on the EBS volume. 11. `scripts/backup_pg.sh` (manual `pg_dump`) and the scheduler's CSV sync upload to S3 from the instance, out through the IGW, with the LabRole credentials (the arrow starts at `db` because the dump is taken inside that container). 12. The LabRole instance profile gives the instance its AWS permissions. The red box lists the paths that are blocked (T6), all measured.

```
Internet --443 (TLS)--> caddy (HTTPS, $DOMAIN) --internal--> mcp (:8001, /mcp) --internal HTTP--> api (:8000)
Clients (Claude, Codex, in-app AI agent) --------Bearer <token>--------^
Telegram <---> bot ---> api <--- scheduler
               bot, api, scheduler --SQL (db:5432, Compose network only)--> db (PostgreSQL 16)
db data dir --> EBS /mnt/pubg-data/postgres      pg_dump (scripts/backup_pg.sh) --> S3 backups/postgres/
```

- **Public ports:** Only `443` (HTTPS) and `80` (ACME certificate challenge) are open to the internet, plus `22` (SSH) restricted to your IP. Ports `8000` (`api`), `8001` (`mcp`) and `5432` (`db`) stay on the internal Docker network and are **not** published. The security group has no rule for `5432`.
- **Database:** PostgreSQL 16 runs as its own `db` container with no `ports:` section. `api`, `bot` and `scheduler` reach it as `db:5432` through `DATABASE_URL`. The `mcp` server has no database access; it calls `api`. See [Database](#database).
> **Current state (2026-12-04 14:26 UTC):** the stack runs on EC2 at `32.202.17.167` and `pubgoracle.duckdns.org` points at it again (HTTPS `/healthz` 200, [evidence](docs/aws-evidence/postgres/14-domain-after-dns-update.md)). The public IP changes after every lab stop/start, so update the DuckDNS record (name without a hyphen) each time; until it propagates use `curl --resolve pubgoracle.duckdns.org:443:<current-ip> https://pubgoracle.duckdns.org/...`.

**Terms used below:** *IGW* = Internet Gateway (the VPC's door to the internet). *ACME* = the protocol Caddy uses to get the free Let's Encrypt certificate on port 80. *MTProto* = Telegram's client protocol (used by the bot). *WAL* = PostgreSQL's write-ahead log, replayed after a crash. *Crash-consistent* = a copy that looks like the disk after a power cut: usable after WAL replay, but not a clean shutdown. *R2/R6/§11* = sections of the CSE363 project brief. The IAM role is always the instance profile `LabInstanceProfile` (role `LabRole`).

- **Data & AI flow:** Telegram listings → scraper → PostgreSQL + CSV/JSON → parser/NLP features → ensemble pricer → fair value + range + security report. Scheduler rebuilds the training dataset, checks drift, runs lifecycle, and syncs exports to S3. External AI clients (Claude, Codex) and the in-app AI agent connect over HTTPS `https://<domain>/mcp` using per-user Bearer tokens verified by `mcp_server`.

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
3. Launch an EC2 instance (Amazon Linux 2023 or Ubuntu) and attach the instance profile `LabInstanceProfile` (role `LabRole`).
4. Create a 10 GiB gp3 EBS volume in the same AZ, attach, format (`mkfs -t ext4`), mount at `/mnt/pubg-data`, add to `/etc/fstab`.
5. Create the S3 bucket with versioning ON and Block Public Access all ON.
6. Point your domain or free subdomain (e.g. DuckDNS) `A` record to the EC2 public IP. **Learner Lab note:** the EC2 public IP changes whenever the instance/lab restarts, so update your DNS `A` record (and SSH `/32` SG rule) after every restart.
7. Bootstrap the instance (Docker, Compose, clone repo, swap). The exact, tested sequence with explanations is in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md); in short:

```bash
# swap: the t3.micro needs it at runtime too (keep the fstab line, or swap is off after a restart)
sudo dd if=/dev/zero of=/swapfile bs=1M count=1536 status=none && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile && echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
sudo mkdir -p /mnt/pubg-data/{models,data,sessions}
sudo chown -R 1000:1000 /mnt/pubg-data/{models,data,sessions}   # never chown /mnt/pubg-data/postgres (uid 999)
git clone https://github.com/xchan404/pubg-oracle.git && cd pubg-oracle
cp .env.example .env   # fill in real values locally, never commit
python3 scripts/create_mcp_token.py --user owner --role write --env-only
# Add DOMAIN, MCP_TOKENS_JSON, INTERNAL_TOKEN, and Telegram keys to .env
bash scripts/aws/seed_models.sh      # one-time: seed models into /mnt/pubg-data/models
bash scripts/aws/deploy_postgres.sh  # one-time: /mnt/pubg-data/postgres (uid 999, mode 700) + POSTGRES_* in .env
C="docker compose -f docker-compose.yml -f compose.aws.yaml"
$C build api && $C build bot scheduler mcp      # one build at a time: 1 GiB RAM
$C pull caddy db && $C up -d --no-build
$C ps                                           # db must show (healthy)
curl -s https://pubgoracle.duckdns.org/healthz   # your DOMAIN from .env
```

The tables are created at startup (`init_db()` runs SQLAlchemy `create_all`, which is idempotent). Root-disk note: the app image is about 2 GB and the `t3.micro` root volume is 8 GiB, so on a rebuild stop the app containers and remove the old app images first (see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)).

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
| `POSTGRES_USER` / `POSTGRES_DB` | PostgreSQL role and database created by the `db` container on first start |
| `POSTGRES_PASSWORD` | PostgreSQL password. Generate it on the host (`openssl rand -hex 24`, or let `scripts/aws/deploy_postgres.sh` do it); it lives only in `.env` (mode 600) |
| `DATABASE_URL` | Leave empty: Compose builds `postgresql+psycopg://…@db:5432/…` from the three values above. Set it only for rollback to SQLite or an external database. Unset outside Compose = local SQLite file (tests, offline scripts) |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` | Optional SQLAlchemy pool per process (defaults 3 / 2) |
| `S3_BUCKET` | S3 bucket name (empty disables S3; also the target of `scripts/backup_pg.sh`) |
| `AWS_REGION` | AWS region (default us-east-1) |
| `DOMAIN` | Public domain / DuckDNS subdomain for Caddy HTTPS |
| `MCP_TOKENS_JSON` | JSON list of SHA-256 token hashes (`token_hash`, `user_id`, `role`) |
| `MCP_TOKENS_FILE` | Optional JSON file path for hashed MCP tokens |
| `MCP_URL` | Streamable HTTP endpoint (`https://<domain>/mcp` or `http://mcp:8001/mcp` in Docker) |
| `MCP_AGENT_TOKEN` | Per-user raw Bearer token used by `agent/` |
| `LLM_PROVIDER` | Agent LLM backend (`openai`, `anthropic`, `gemini`, `openai_compatible`, `groq`, `openrouter`, `ollama`, `local`) |
| `LLM_MODEL` | Model ID for the agent (for Groq, pick an active tool-calling model from `https://console.groq.com/docs/models`, e.g. `openai/gpt-oss-20b`) |
| `LLM_API_KEY` | API key for the selected LLM provider |
| `LLM_BASE_URL` | Base URL for OpenAI-compatible providers (`https://api.groq.com/openai/v1` for Groq; leave empty for OpenAI/Anthropic/Gemini) |

## Database

**Production:** PostgreSQL 16 (`postgres:16.16-bookworm`) in its own `db` container.

- **Isolation (two levels, brief R2):** `db` has no `ports:` section, so it is reachable only as `db:5432` on the Compose network, and the security group has no rule for `5432`. Verified on 2026-12-04: `docker compose port db 5432` → `:0`, no host listener on 5432, external TCP to 5432 times out ([evidence](docs/aws-evidence/postgres/README.md)).
- **Who connects:** `api`, `bot` and `scheduler` through one SQLAlchemy engine (`database/db.py`) built from `DATABASE_URL` (driver: psycopg 3). Each process keeps a small pool (`pool_size=3`, `max_overflow=2`, `pool_pre_ping`) and sets `application_name`, so `pg_stat_activity` shows which container holds which connection. `mcp` has no database access; it calls `api`.
- **Storage:** data dir bind-mounted from the EBS volume, `/mnt/pubg-data/postgres` (owner uid/gid 999 = `postgres` in the image, mode 700; created by `scripts/aws/deploy_postgres.sh`). Locally it is the named volume `pg-data`.
- **Schema:** created from the SQLAlchemy models at startup (`init_db()` → `create_all`, idempotent). Upserts use `INSERT … ON CONFLICT` (`database.db.upsert`), which works on PostgreSQL and SQLite and is safe with several writer processes.
- **SQLite is used only** by the unit tests (default when `DATABASE_URL` is unset), by the offline analysis scripts `eda.py`, `process_data.py` and `analyze_impact.py` (they read a local copy of `data/raw/sqlite/pubg_accounts.db` on purpose), and as the rollback copy on the instance.

### Run locally with PostgreSQL

```bash
cp .env.example .env          # set POSTGRES_PASSWORD (openssl rand -hex 24); leave DATABASE_URL empty
docker compose -f docker-compose.yml -f compose.dev.yaml up --build
# optional: the PostgreSQL integration tests against a throwaway container
# (the test fixture drops tables, so it only runs on a database whose name contains "test")
docker run -d --name pg-test -e POSTGRES_PASSWORD=test -e POSTGRES_DB=pubg_test -p 127.0.0.1:55432:5432 postgres:16.16-bookworm
TEST_DATABASE_URL=postgresql+psycopg://postgres:test@127.0.0.1:55432/pubg_test python -m pytest -q -m postgres
```

### Migrating the SQLite data

`scripts/migrate_sqlite_to_postgres.py` copies every table in batches from a SQLite **backup** file (opened read-only) into PostgreSQL, resets the id sequences and compares row counts plus min/max/sum spot checks; it exits 1 on any mismatch. Re-running is safe: rows whose key already exists are compared with the source and must be identical; a different row under the same key (for example one the app wrote before the copy) is reported as a mismatch. Run it **before the first full `up`** or with `api`, `bot` and `scheduler` stopped (`--truncate` empties the target for a full re-copy). `--anonymize` (needs `ANON_SALT`) replaces Telegram @handles, t.me / wa.me links, phone numbers and user fields with keyed hashes; use it for any copy that leaves the instance, because the course allows synthetic/test data only.

```bash
C="docker compose -f docker-compose.yml -f compose.aws.yaml"
$C stop api bot scheduler                      # no writers during the copy
sqlite3 /mnt/pubg-data/data/raw/sqlite/pubg_accounts.db ".backup '/mnt/pubg-data/backups/pre_pg.db'"
$C up -d db
docker compose -f docker-compose.yml -f compose.aws.yaml run --rm --no-deps \
  -v /mnt/pubg-data/backups:/backups:ro api \
  python scripts/migrate_sqlite_to_postgres.py --source /backups/pre_pg.db
$C up -d --no-build
```

### Backup and restore

```bash
cd ~/pubg-oracle && set -a && . ./.env && set +a   # S3_BUCKET etc. for this shell
C="docker compose -f docker-compose.yml -f compose.aws.yaml"
bash scripts/backup_pg.sh      # manual: pg_dump -Fc inside db → /mnt/pubg-data/backups → s3://$S3_BUCKET/backups/postgres/ (instance role, no keys)
# restore into the live db: stop the writers, restore in one transaction, start again
aws s3 cp s3://$S3_BUCKET/backups/postgres/<file>.dump /tmp/restore.dump
$C stop api bot scheduler mcp
$C exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner --single-transaction --exit-on-error' < /tmp/restore.dump
$C up -d --no-build
```

The backup was run for real and restored into a throwaway container with matching row counts ([evidence](docs/aws-evidence/postgres/08-backup-restore.md)); the restore into the **live** database (commands above) was not run. Backups are manual: run `backup_pg.sh` before risky changes (no cron job is set up). An EBS snapshot of the running database is only **crash-consistent**: PostgreSQL recovers it by replaying WAL (shown in [T5](docs/aws-evidence/tests/T5.md)), but `pg_dump` is the consistent backup.

### Rollback to SQLite

The original SQLite file is kept unchanged at `/mnt/pubg-data/data/raw/sqlite/pubg_accounts.db` (pre-migration backup also in `s3://<bucket>/backups/sqlite/`). To roll back on the instance:

```bash
cd ~/pubg-oracle
bash scripts/backup_pg.sh || true                           # keep what was written to PostgreSQL meanwhile (skip if db is broken)
sed -i '/^DATABASE_URL=/d' .env
echo 'DATABASE_URL=sqlite:////app/data/raw/sqlite/pubg_accounts.db' >> .env   # the /app/data mount is still there
C="docker compose -f docker-compose.yml -f compose.aws.yaml"
$C up -d --no-build --no-deps api bot scheduler mcp        # --no-deps: do not wait for db (it may be the broken part)
$C stop db                                                  # optional, after the apps are up
curl -s https://pubgoracle.duckdns.org/health/data          # your DOMAIN
```

Full rollback to the previous compose files and code: `git checkout 451efbe` (last commit before this migration), then rebuild with the image procedure in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). Rows written to PostgreSQL after the migration are not copied back automatically; they stay in the `pg_dump` file. The rollback steps are written down but were **not executed** on 2026-12-04. The live SQLite file's sha256 was the same before and after the migration ([evidence](docs/aws-evidence/postgres/11-t2-logs-sqlite-recheck.md)). Compose accepts `docker-compose.yml` as well as the `compose.yaml` name used in the brief.

### Engineering decision: PostgreSQL in a separate, unpublished container

| Field | Content |
|---|---|
| Decision question | Where should the application's relational data live on a single EC2 instance? |
| Alternatives | (1) SQLite file on the EBS volume shared by three containers (previous design), optionally improved with WAL mode. (2) PostgreSQL container on the same instance, data on EBS, port not published. (3) Amazon RDS for PostgreSQL. |
| Criteria | Fit with the brief (R2/R6: "API + database" services, database port not published), safety with three writer processes, backup quality, cost and lab permissions, effort. |
| Sources | Course brief §5 R2 and R6 (core design names an application and a database container with an unpublished port); SQLite, "Appropriate Uses" (https://www.sqlite.org/whentouse.html: one writer at a time per database file; many concurrent writers → client/server); PostgreSQL 16 `pg_dump` (https://www.postgresql.org/docs/16/app-pgdump.html: consistent backups while the database is in use). Checked 2026-12-04. For fairness to (1): WAL mode would work here (one host, local EBS filesystem) and lets readers run during a write, but it still allows one writer at a time. |
| Evidence | **Measured:** db isolation checks and timeouts ([T6](docs/aws-evidence/tests/T6.md)); `pg_dump` → S3 → restore with equal row counts ([08](docs/aws-evidence/postgres/08-backup-restore.md)); crash recovery of a running-DB snapshot ([T5](docs/aws-evidence/tests/T5.md)); migration of two tables of 56,006 rows each in about 12 s ([03](docs/aws-evidence/postgres/03-migration-local-test.md)); the stack needs more than the 913 MiB RAM (427 MiB RAM + 391 MiB swap, [11](docs/aws-evidence/postgres/11-t2-logs-sqlite-recheck.md)). **Estimated:** none; RDS cost was not priced (RDS would also need instructor approval as a new chargeable service, brief §11). **Opinion:** a separate DB service makes the "two cooperating services" requirement easier to defend than a shared file. |
| Choice and justification | (2). It matches the brief's reference design, gives row-level locking and a real network boundary between three writers, and allows consistent online backups with `pg_dump`, without new AWS cost. |
| Limitations | Single container, no replication or failover; memory is tight on a t3.micro (swap needed); a bigger workload or an availability requirement would justify RDS (if the lab allows) or a second instance in the private subnet. |

This is decision 1 of 3. Decision 2 (database placement: Compose network vs a second EC2 in the private subnet) and decision 3 (base image: slim vs Alpine vs distroless) are in [docs/decisions/](docs/decisions/README.md).

## Remote MCP Server & AI Agent

### What the bonus adds

The CSE363 bonus extension adds a remote authenticated **Streamable HTTP MCP server** (`mcp_server/`) exposed exclusively over HTTPS on port 443 via Caddy (`https://pubgoracle.duckdns.org/mcp`), a per-user **alert-rules API** (`api/user_rules.py` backed by PostgreSQL), and an **in-app AI agent** (`agent/`) that discovers all tools at runtime via `list_tools()` and executes a bounded tool-calling loop against any external or local LLM (Groq, OpenAI, Anthropic, Gemini, Ollama) — alongside Claude's Custom Connector and Codex CLI sharing the exact same `/mcp` endpoint.

### Architecture in one paragraph

External AI clients (Claude Custom Connector, Codex CLI) and the in-app agent (`agent/`) authenticate to `https://pubgoracle.duckdns.org/mcp` with per-user Bearer tokens over HTTPS on port 443; Caddy terminates Let's Encrypt TLS and proxies `/mcp*` (with streaming `flush_interval -1`) to the internal `mcp:8001` container while returning `403` on `/internal/*`, `/user/*`, `/rules*`, and `/mlops/retrain`. Inside the Compose network, `mcp_server` verifies each Bearer token's SHA-256 digest into `(user_id, role)`, validates all tool arguments server-side, strips any model-supplied `user_id`, and calls `api:8000` using `INTERNAL_TOKEN` + `X-User-Id`, while `api`, `bot`, and `scheduler` share the unpublished PostgreSQL 16 database (`db:5432`) backed by EBS and S3.

### Authentication & rejection model

- **MCP Endpoint:** `https://pubgoracle.duckdns.org/mcp` (Streamable HTTP, no stdio).
- **Per-user Bearer tokens:** Every request to `/mcp` requires `Authorization: Bearer <token>`, verified with `hmac.compare_digest` against SHA-256 digests in `MCP_TOKENS_JSON` / `MCP_TOKENS_FILE`.
- **Roles & per-user scoping:** Each token maps strictly to `(user_id, role)` (`"read"` or `"write"`). Tools never accept a `user_id` argument from the model; `user_id` is taken solely from the verified token.
- **Rejection behavior (3 cases):**
  1. **Missing `Authorization` header:** HTTP `401 Unauthorized` with `{"error":"unauthorized","detail":"Valid Bearer token required"}`.
  2. **Wrong / unknown Bearer token:** HTTP `401 Unauthorized` with `{"error":"unauthorized","detail":"Valid Bearer token required"}`.
  3. **`read` token calling a `write` tool (`set_alert_rule` or `delete_alert_rule`):** HTTP `200` SSE JSON-RPC tool-level error `"isError": true` containing `Error executing tool <name>: Forbidden: user '<user_id>' has role 'read'; 'write' role required`.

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

Never commit raw tokens or `.env`. Token hashes can live in `MCP_TOKENS_JSON` in `.env` or a dedicated gitignored `MCP_TOKENS_FILE`. The `mcp` container has no database access and no app data volumes; it communicates solely with `http://api:8000`.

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

The agent discovers tools dynamically via MCP `list_tools()`, logs discovered tool names first, executes a bounded loop (up to 8 steps) logging each tool call + trimmed result and treating tool outputs as untrusted data, and prints the final answer:

```bash
export MCP_URL="https://pubgoracle.duckdns.org/mcp"
export MCP_AGENT_TOKEN="<your-agent-write-token>"
export LLM_PROVIDER="groq"
export LLM_MODEL="openai/gpt-oss-20b"          # from https://console.groq.com/docs/models
export LLM_BASE_URL="https://api.groq.com/openai/v1"
export LLM_API_KEY="<your-groq-llm-key>"
```

One-line **read-only** task (live HTTPS endpoint):

```bash
python -m agent "Give me the PUBG Oracle market summary and check my alert rules."
```

One-line **create/update** task (live HTTPS endpoint — evaluates a listing and creates a rule):

```bash
python -m agent --demo
```

Or inside Docker Compose (using `.env`):

```bash
docker compose -f docker-compose.yml -f compose.aws.yaml --profile agent run --rm -e MCP_URL=https://pubgoracle.duckdns.org/mcp agent --demo
```

### Connecting Claude (Claude Code CLI & Custom Connector)

**Primary demo method — Claude Code CLI:**

Store your read token outside the repository (e.g. `~/.pubgoracle/claude-read-token.txt`), add the server at `user` scope so no secret is written inside the repo, and verify connection:

```powershell
$tok = (Get-Content -Raw "$HOME\.pubgoracle\claude-read-token.txt").Trim()
claude mcp add -s user --transport http pubgoracle https://pubgoracle.duckdns.org/mcp --header "Authorization: Bearer $tok"
claude mcp list   # -> pubgoracle: https://pubgoracle.duckdns.org/mcp (HTTP) - ✓ Connected
```

**Alternative method — `claude.ai` Custom Connector (Web UI):**

1. Open Claude → **Customize → Connectors → "+ Add" → "Add custom connector"**.
2. Paste URL: `https://pubgoracle.duckdns.org/mcp` → click **Continue**.
3. Under **Sign-in method**, choose **"API key"**.
4. Paste your **read** token (use a `read` token for safe listing/market queries, or a `write` token only if you want Claude to create/update/delete personal alert rules).
5. Set **"Send as"** to **"Authorization: Bearer"** → click **Add**.
6. Confirm the 7 PUBG Oracle tools appear in Claude. See [docs/evidence/CLAUDE-CONNECTOR.md](docs/evidence/CLAUDE-CONNECTOR.md).

### Connecting Codex

Export your token in your shell (never write raw tokens into `config.toml`), then register the server with `codex mcp add`:

```bash
export MCP_TOKEN="<your-mcp-token>"
codex mcp add pubgoracle --url https://pubgoracle.duckdns.org/mcp --bearer-token-env-var MCP_TOKEN
```

Resulting `~/.codex/config.toml` snippet:

```toml
[mcp_servers.pubgoracle]
url = "https://pubgoracle.duckdns.org/mcp"
bearer_token_env_var = "MCP_TOKEN"
```

Run `/mcp` inside Codex to confirm `pubgoracle` and its 7 tools are listed. See [docs/evidence/CODEX.md](docs/evidence/CODEX.md).

### Demo Commands & Expected Output

| Check | Command | Expected Output |
|---|---|---|
| Health check | `curl -sS -o /dev/null -w '%{http_code}\n' https://pubgoracle.duckdns.org/healthz` | `200` |
| No token (rejected) | `curl -i -s -X POST https://pubgoracle.duckdns.org/mcp -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'` | `HTTP/1.1 401 Unauthorized` (`{"error":"unauthorized","detail":"Valid Bearer token required"}`) |
| Wrong token (rejected) | `curl -i -s -X POST https://pubgoracle.duckdns.org/mcp -H "Authorization: Bearer wrong-token" -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"initialize"}'` | `HTTP/1.1 401 Unauthorized` |
| `read` token calling `write` tool | `curl -i -s -X POST https://pubgoracle.duckdns.org/mcp -H "Authorization: Bearer $READ_TOKEN" -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" -d '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"set_alert_rule","arguments":{"name":"test","max_price_egp":5000}}}'` | SSE payload containing `"isError":true` and `Forbidden: user '...' has role 'read'; 'write' role required` |
| Valid `tools/list` | `curl -s -X POST https://pubgoracle.duckdns.org/mcp -H "Authorization: Bearer $READ_TOKEN" -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'` | SSE JSON listing all 7 tools |

Step-by-step video recording checklist: [docs/DEMO-CHECKLIST.md](docs/DEMO-CHECKLIST.md) (`docs/DEMO-RUNBOOK.md` will be added right after live EC2 verification of the Groq agent commands).

## Testing

Run `python -m pytest -q` — **242 passed, 11 skipped** (2026-12-04, Python 3.12: the 221 earlier tests plus 21 for engine selection, the portable upsert and anonymization). The 11 skipped tests are the PostgreSQL integration suite (`-m postgres`); with `TEST_DATABASE_URL` pointing at a real PostgreSQL 16.16 container they gave **11 passed** (outputs: [docs/aws-evidence/postgres/13-test-runs.md](docs/aws-evidence/postgres/13-test-runs.md)). Test evidence T1–T8 lives in [docs/aws-evidence/](docs/aws-evidence/README.md) (AWS console/CLI outputs). Bonus demo shot list is in [docs/demo-script.md](docs/demo-script.md), recording checklist in [docs/DEMO-CHECKLIST.md](docs/DEMO-CHECKLIST.md), and verification status is tracked in [docs/bonus-checklist.md](docs/bonus-checklist.md). The deployment runbook is at [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Troubleshooting

- **FloodWait:** Telegram rate limits; the scraper sleeps and resumes automatically.
- **Model not loaded:** ensure `models/*.pkl` exist; retrain via `/api/admin/retrain` (authenticated) or run `ml/train.py`.
- **Lab session reset / new public IP:** re-run EC2 bootstrap if needed, update your DNS `A` record (`<domain>` → new EC2 IP), update SSH `/32` SG rule, and update `ALLOWED_ORIGINS`.
- **MCP / Caddy TLS fails or Claude rejects URL:** port `443` (and `80` for ACME) must be open in the EC2 Security Group, the domain must resolve to the EC2 IP with a valid HTTPS certificate, and `localhost` cannot be used for Claude's remote connector.
- **HTTP 401 on `/mcp`:** `Authorization: Bearer <token>` is missing, malformed, or does not match any SHA-256 entry in `MCP_TOKENS_JSON` / `MCP_TOKENS_FILE`.
- **Disk full on EBS:** extend the volume or clean `data/` exports and old dumps in `/mnt/pubg-data/backups`.
- **`db` not healthy / app containers waiting:** `docker compose logs db`; check `/mnt/pubg-data/postgres` is owned by `999:999` with mode `700` (`bash scripts/aws/deploy_postgres.sh` fixes it) and that `POSTGRES_PASSWORD` is set in `.env`.
- **Instance stops answering SSH after `up -d`:** memory. Make sure swap is on (`swapon --show`); reboot with `aws ec2 reboot-instances` if needed.

## Teardown / cleanup

1. `docker compose -f docker-compose.yml -f compose.aws.yaml down` on the instance.
2. Terminate the EC2 instance.
3. Delete the EBS volume and snapshots, including the T5 test resources kept on 2026-12-04: volume `vol-063786c935f8a2fbe`, snapshots `snap-019dd6a7e93e280d2` and `snap-0ed20ce8f336d7271` (see [T5](docs/aws-evidence/tests/T5.md)).
4. Empty and delete the S3 bucket.
5. Verify lab credit stopped moving.

## Remaining limitations and technical risks

| Limitation / Risk | Mitigation / Status |
|---|---|
| API on port 8000 plain HTTP open to internet (Milestone B) | Mitigated: port 8000 is removed from public compose (`docker-compose.yml`); Caddy terminates TLS on port 443 |
| `/evaluate` and `/mlops/retrain` have no built-in auth/rate limit | Partially mitigated: `api` is internal-only and Caddy blocks `/mlops/retrain`, `/user/*`, `/internal/*`, `/rules*` (403); `/evaluate` stays open on HTTPS without rate limiting |
| AWS Academy Learner Lab: public IP changes on restart, sessions end (~4h), resources are not permanent | Mitigated by EBS persistence + S3 backups + bootstrap scripts; accepted as a lab constraint |
| Single EC2 `t3.micro`, single AZ (`us-east-1a`), no autoscaling or multi-region backup beyond S3 | Accepted for CSE363 project scope; automated S3 export sync + EBS snapshots provide recovery |
| Single PostgreSQL container, no replication or failover; one EBS volume | Accepted for single-node scale; manual `pg_dump` backups to versioned S3 (`scripts/backup_pg.sh`, restore into a throwaway container tested; no cron job) and EBS snapshots |
| An EBS snapshot of the running database is only crash-consistent | PostgreSQL recovers it by WAL replay (tested in T5); use `pg_dump` (or stop `db` first) for a consistent copy |
| `t3.micro` memory: the stack uses more than the 913 MiB RAM (427 MiB RAM + 391 MiB swap measured on 2026-12-04 13:44 UTC); without swap the instance stopped answering once | Swap file listed in `/etc/fstab` (comes back after stop/start, verified); Postgres tuned small (`shared_buffers=64MB`, `max_connections=40`); a larger instance would remove the risk |
| Root volume 8 GiB: a rebuild of the ~2 GB app image does not fit next to the old image | Rebuild procedure stops app containers and removes old app images first (short downtime) |
| Scraped Telegram text contains sellers' @handles, links and a few phone numbers | Production DB holds no scraped data (0 rows on 2026-12-04). The local migration test used a copy of the real development data in a throwaway container on the laptop (only counts published). Any copy that leaves the instance must use `--anonymize`; `channel_username` (public channel names) is not hashed |
| No Elastic IP: the public IP changes after each lab stop/start, so the DuckDNS `A` record must be updated each time (it was stale for part of 2026-12-04 and checks used `curl --resolve`) | Owner updates `pubgoracle.duckdns.org` after each start; [docs/DEMO-CHECKLIST.md](docs/DEMO-CHECKLIST.md) lists the steps |
| Rollback to SQLite and restore into the live database are documented but not executed | Restore tested into a throwaway container; the SQLite file is unchanged and backed up in S3 |
| Scheduler write to PostgreSQL not observed (its cycle stops early: dataset CSV missing, same as before the migration) | `api` writes were verified (MCP alert rule, T3 record) |
| T5 test volume and snapshot kept (small EBS charge) | Listed in Teardown; delete after review |
| Telegram bot requires real credentials (`API_ID`, `API_HASH`, `BOT_TOKEN`, `MY_CHAT_ID`); without them it restarts | Accepted; operator supplies real credentials in `.env` on the instance (never committed) |
| No dataset CSV uploaded by default, so scheduler and market endpoints can return empty data | Accepted; `/evaluate` still works with pre-trained `models/*.pkl`, and dataset populates as listings are scraped/evaluated |
| Model quality limits and distribution drift on evolving Arabic listing slang | Partially mitigated via conformal prediction intervals, PSI drift check in `/mlops/status`, and feedback-loop retraining |
| Internal `/user/*` API trusts `X-User-Id` supplied by the MCP server; with an empty `INTERNAL_TOKEN` the trust boundary is the Docker network | Set a strong `INTERNAL_TOKEN` in `.env`; Caddy blocks `/user/*` from the internet and neither `api` nor `mcp` publishes a port |

## Team and contributions

| Name | Student ID | Lead area | Area artefacts (see [docs/CONTRIBUTIONS.md](docs/CONTRIBUTIONS.md)) |
|---|---|---|---|
| Mohamed Soliman | 23101462 | Docker & deployment | Dockerfile, Compose files, Caddy, PostgreSQL migration (PR #1) |
| Ahmed Ebrahem | 23102354 | AWS compute & networking | VPC/subnets/SG/EC2 evidence, T6 |
| Mahmoud Emad | 23101474 | Solution architect & researcher | architecture diagram, decision records |
| Kareem Mahmoud | 23101440 | Identity & storage | EBS/S3 evidence, backups, IAM matrix, T4/T5 |
| Youssef Ahmed Saad | 23101507 | Automation & cost | `scripts/aws/`, T7, cost table |
| Ahmed Fadlallah | 22101408 | Testing & documentation | tests, evidence index, README, technical report |

All commits in git history are under Mohamed Soliman's identities; the other members' individual work is not recorded in git (details and the note in [docs/CONTRIBUTIONS.md](docs/CONTRIBUTIONS.md)).

## Contribution log & AI assistance

- Initial repository commits were authored under `Mohamed Habib (xchan404)` and `oracle-dev`. See [docs/CONTRIBUTIONS.md](docs/CONTRIBUTIONS.md) for the full `git shortlog` breakdown.
- AI assistance (Cursor/Codex, and Claude Code for the PostgreSQL migration on 2026-12-04) was used for scaffolding, refactoring, deployment and documentation; all code was reviewed and tested by the team. No credentials are committed.
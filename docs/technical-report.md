# PUBG Oracle — Technical Report (CSE363 Cloud Computing)

**Date:** 2026-12-10 · **Repository:** `xchan404/pubg-oracle` · **Region:** AWS `us-east-1` (Learner Lab)

Every statement below points to a file or a command output in the repository. Where the evidence does not exist, the section says **gap**. Evidence labels: *measured* (real command output), *estimate*, *opinion*.

---

## 1. Problem, users and scope

**Problem.** PUBG Mobile accounts are traded in Arabic-language Telegram channels with free-text listings. Buyers cannot tell whether an asking price is fair or whether a listing is risky. **Users:** buyers and resellers who read those channels, and the operator who runs the service.

**Workflows (MVP):**

1. *Evaluate a listing* — paste the listing text, get a fair price, a range, a verdict and a security report (`POST /evaluate`, dashboard at `/`). Verified live over HTTPS in T1; since 2026-12-10 it needs a signed-in user or a service token (MCP `evaluate_listing`) ([T1.md](aws-evidence/tests/T1.md)).
2. *Create and manage personal alert rules* — create, list and delete rules through the authenticated MCP server (`set_alert_rule`, `list_my_alert_rules`, `delete_alert_rule`); rules persist in PostgreSQL. Verified live: a write token created row `id 1` and deleted it ([postgres/07](aws-evidence/postgres/07-mcp-write-to-postgres.md)).

**Persistent data:** PostgreSQL tables (users, alert rules, scraped listings, checkpoints, payments; schema in `database/models.py`). **Object storage:** S3 for `pg_dump` backups, model artefacts and exports, with versioning (T4).

**Scope limits:** the production database holds no scraped listings (0 rows in all 13 tables at migration time, [postgres/01](aws-evidence/postgres/01-sqlite-backup-before.md)); the Telegram bot cannot start without real Telegram credentials (T2).

## 2. Architecture

![Architecture](architecture.png)

Source: [`architecture.svg`](architecture.svg); how to read it and the meaning of each numbered arrow: README → *Architecture*.

- **One EC2 instance** (`i-0a52583fd325b9e87`, t3.micro, Amazon Linux 2023, `us-east-1a`) in the **public subnet** `10.0.1.0/24` of VPC `10.0.0.0/16`; the **private subnet** `10.0.2.0/24` has no route to the Internet Gateway and hosts nothing ([step1-networking.md](aws-evidence/step1-networking.md)).
- **Docker Compose** runs `caddy` (the only container with published ports, 80/443), `api` (FastAPI, :8000 internal), `mcp` (Streamable-HTTP MCP server, :8001 internal), `db` (PostgreSQL 16.16, :5432 internal, no `ports:`), `scheduler`, `bot`; `agent` is an on-demand profile.
- **Data flow:** users and AI clients → IGW → security group (443) → Caddy → `api` / `mcp` → `api` → `db:5432`. `db` stores its data on the **EBS** volume (`/mnt/pubg-data/postgres`). `scripts/backup_pg.sh` uploads `pg_dump` files to **S3**. The instance's AWS access comes from the **IAM** instance profile `LabInstanceProfile` (role `LabRole`).

## 3. AWS services and why

| Service | What we use | Why (evidence) |
|---|---|---|
| EC2 | one t3.micro, AL2023 | full control over Docker Compose; smallest general-purpose type ([step3-ec2.md](aws-evidence/step3-ec2.md)). Its 913 MiB RAM needs swap at runtime (*measured*: 427 MiB RAM + 391 MiB swap, [postgres/11](aws-evidence/postgres/11-t2-logs-sqlite-recheck.md)) |
| VPC | custom VPC, public + private subnet, IGW, two route tables, one security group | brief R2; SG inbound only 80/443 (world) and 22 (two /32s) — [T7.md](aws-evidence/tests/T7.md) output |
| EBS | 10 GiB gp3 data volume at `/mnt/pubg-data` (PostgreSQL data, models, sessions, backups) | block storage for a live database; survives container recreation and EC2 stop/start (T3) |
| S3 | one bucket, versioning on, all Block Public Access flags on | backups and artefacts are objects read rarely and shared by URL; versioning protects against overwrite (T4) |
| IAM | `LabInstanceProfile` → `LabRole` on the instance; `voclabs` for the team | no access keys on the host ([iam-permission-matrix.md](iam-permission-matrix.md)) |
| AWS CLI | operations across EC2, EBS, S3; scripts in `scripts/aws/` | repeatable, recorded evidence (T7) |

Not used: RDS, NAT Gateway, Elastic IP, CloudWatch alarms (*measured*: 0 NAT gateways and 0 Elastic IPs in the account, [cost inputs](#10-cost-estimate)). The Pricing API is denied in the Learner Lab (`pricing:GetProducts` AccessDenied, command run 2026-12-10).

## 4. Docker and Compose

- **One image** from a student-authored [`Dockerfile`](../Dockerfile) for all Python services; **multi-stage** (builder venv → `python:3.12-slim` runtime) and **non-root** (`appuser`). *Measured:* image 2.98 GB → 2.61 GB; clean rebuild time and idle memory unchanged within run-to-run noise ([r6-improvements.md](evidence/r6-improvements.md)).
- **Compose** ([`docker-compose.yml`](../docker-compose.yml) + [`compose.aws.yaml`](../compose.aws.yaml)): health checks (`pg_isready` for `db`, `/healthz` for `api` and `mcp`), `restart: unless-stopped`, `depends_on: condition: service_healthy` on `db`. `.env.example` has placeholders only (empty `POSTGRES_PASSWORD`).
- **Operations shown:** build, start, logs, health, recreate and recovery — T2, T3, T8.

## 5. Storage and persistence

| Data | Where | Why | Proof |
|---|---|---|---|
| PostgreSQL data dir | EBS bind mount `/mnt/pubg-data/postgres` (uid 999, mode 700) | low-latency block storage for a running database | T3: synthetic record survives `--force-recreate` of `db` and `api` and an EC2 stop/start ([T3.md](aws-evidence/tests/T3.md)) |
| Database backups | S3 `backups/postgres/` (`pg_dump -Fc`) | consistent online backup, versioned, off the instance | dump uploaded and restored into a throwaway container, 13/13 tables match ([postgres/08](aws-evidence/postgres/08-backup-restore.md)) |
| Volume snapshots | EBS snapshot of the data volume | whole-volume recovery | snapshot of the running DB restored; PostgreSQL replayed WAL and the record was read (T5) — crash-consistent, not application-consistent |
| Models (`*.pkl`) | EBS `/mnt/pubg-data/models`; copies in S3 `models/` and GitHub release `models-2026-12-10` | not in git (binary artefacts) | `scripts/aws/seed_models.sh` seeds from the checkout or S3 |

Container storage vs Docker volumes vs EBS: a container's writable layer disappears on `docker compose rm`; a named volume survives container recreation but lives on the root disk; the EBS bind mount survives recreation, instance stop/start and can be snapshotted (T3, T5).

## 6. Security and network boundaries

- **Database isolated at two levels (R2):** no published port (`docker compose port db 5432` → `:0`, no host listener) and no SG rule for 5432. *Measured:* external TCP to 5432 **times out** from the allowed IP and from a phone hotspot; api → `db:5432` works ([T6.md](aws-evidence/tests/T6.md), [T6b](evidence/T6b.md), [T6c](evidence/T6c.md)).
- **Admin access:** SSH only from two /32 addresses; from another network it times out (T6c).
- **Public entry:** Caddy terminates TLS (Let's Encrypt) and returns 403 for `/internal*`, `/user*`, `/rules*`, `/mlops/retrain` ([caddy-403.txt](aws-evidence/caddy-403.txt)).
- **MCP:** every request needs a Bearer token checked against SHA-256 hashes; no token → 401; a read token cannot call write tools ([postgres/07](aws-evidence/postgres/07-mcp-write-to-postgres.md)).
- **Closed in the final-gap work** (merged to `main` in PR #4, `0b7b481`): `POST /evaluate` now requires a signed-in user or a service/admin token (anonymous → 401), and `GET /media/{key}` only signs keys under `media/`. Before that fix, `/media` returned a working presigned URL for a database backup to anyone (*measured* live 2026-12-10). Both are deployed and verified live on 2026-12-10 12:40 UTC (anonymous `/evaluate` → 401; `/media/backups/...` → 403; [gap1-market-500.md](evidence/gap1-market-500.md)).
- **IAM:** instance role only; `iam:CreateUser` denied ([iam-permission-matrix.md](iam-permission-matrix.md)).
- **Secrets:** `.env` is git-ignored and mode 600 on the instance; the Postgres password was generated on the host and has 0 hits in git files and history (scan of 2026-12-04, [postgres/README](aws-evidence/postgres/README.md)).

## 7. Testing

**Automated:** `python -m pytest -q` → **256 passed, 11 skipped** (2026-12-10, `main`, locally and in CI); the 11 skipped are the PostgreSQL integration suite, which passed 11/11 against PostgreSQL 16.16 on 2026-12-04 ([postgres/13](aws-evidence/postgres/13-test-runs.md)). CI runs ruff, mypy and pytest on every pull request.

**Cloud tests** — full table with steps, expected and actual results: [test-matrix.md](evidence/test-matrix.md).

| Test | Result | Date |
|---|---|---|
| T1 Reachability (HTTPS dashboard + evaluate) | PASS | 2026-12-10 |
| T2 Container cooperation | PASS (bot blocked: Telegram keys) | 2026-12-04 |
| T3 Persistence (recreate + EC2 stop/start) | PASS | 2026-12-04 |
| T4 S3 versioning + presigned URL + public 403 | PASS | 2026-12-10 |
| T5 EBS snapshot restore + pg_dump restore | PASS | 2026-12-04 |
| T6 Security: allowed api→db, 443; blocked 5432, SSH from hotspot; IAM deny | PASS | 2026-12-04 / 2026-12-10 |
| T7 AWS CLI across EC2, EBS, S3 + script | PASS | 2026-12-10 |
| T8 Stop api → diagnose → recover | PASS | 2026-12-10 |

**Demo video and the live site:** the bonus demo video (`artifacts/video/mcp-demo.mp4`) was recorded on 2026-12-05, before `POST /evaluate` required authentication; beat 1 (`10.00–67.76 s`) shows an anonymous browser evaluation. Since the 2026-12-10 deploy, anonymous calls return **401** (verified live, [gap1-market-500.md](evidence/gap1-market-500.md)); evaluation needs a Telegram sign-in, the service token or the admin token. The video was not re-recorded.

## 8. Engineering decisions (summary)

| # | Question | Choice | Key evidence |
|---|---|---|---|
| 1 | Where does relational data live? | PostgreSQL in its own unpublished container (vs SQLite on EBS, vs RDS) | isolation tests, pg_dump restore, crash recovery (*measured*) — README → *Engineering decision* |
| 2 | Database placement | Compose network + SG on the app instance (vs a second EC2 in the private subnet without NAT) | 5432 times out from two networks (*measured*); private subnet cannot pull images without NAT/endpoints — [02](decisions/02-database-placement.md) |
| 3 | Base image/build | multi-stage on `python:3.12-slim` (vs Alpine, distroless) | −366 MB measured; build time/memory unchanged; Alpine/distroless not measured — [03](decisions/03-base-image-build.md) |

## 9. Limitations and technical risks

- **Root disk is tight:** the 8 GiB root volume holds the OS, the 1.5 GiB swap file and the images; the 2026-12-10 deploy first failed with `No space left on device` (fixed by removing a stale image). A larger root volume would remove this risk.
- **Not tested:** a signed-in dashboard user inside Telegram calling `/evaluate` (needs a real Telegram session); the service and MCP paths are tested live.
- **Market analytics need a dataset:** without `data/parsed/csv/all_parsed_accounts.csv` the `/market/*` endpoints return empty results (summary, trust) or 503 (others) — correct behaviour, but no analytics in production.
- **Single instance, single AZ, no replication;** the t3.micro needs swap; the public IP changes after every lab stop/start and DuckDNS must be updated by hand.
- **Backups are manual** (`scripts/backup_pg.sh`, no schedule); EBS snapshots of the running DB are only crash-consistent.
- **LabRole is broader than needed** (e.g. `iam:ListUsers` allowed) and cannot be narrowed in the Learner Lab.
- **Telegram bot** cannot run without real `API_ID`, `API_HASH`, `BOT_TOKEN`.
- **Team attribution:** all commits are under one member's identities ([CONTRIBUTIONS.md](CONTRIBUTIONS.md)).

## 10. Cost estimate

Assumptions: `us-east-1`, on-demand, the instance running 24 h × 30 days = 720 h (an upper bound: the Learner Lab stops the instance at the end of each session). Prices read from the official AWS pages on 2026-12-10. Usage *measured* on 2026-12-10 (`aws ec2 describe-volumes`, `aws s3 ls --summarize`, `describe-addresses`, `describe-nat-gateways`).

| Item | Usage (measured) | Price (source) | Monthly (estimate) |
|---|---|---|---|
| EC2 t3.micro | 720 h | $0.0104 / h — [aws.amazon.com/ec2/instance-types/t3](https://aws.amazon.com/ec2/instance-types/t3/) | $7.49 |
| Public IPv4 (auto-assigned) | 720 h | $0.005 / h — [aws.amazon.com/vpc/pricing](https://aws.amazon.com/vpc/pricing/) | $3.60 |
| EBS gp3 | 28 GiB (8 root + 10 data + 10 T5 test volume) | $0.08 / GB-month — example rate on [aws.amazon.com/ebs/pricing](https://aws.amazon.com/ebs/pricing/); region not stated on that page | $2.24 (≈ $1.44 after deleting the test volume) |
| EBS snapshots | 2 snapshots of a 10 GiB volume (billed on changed blocks; real size not shown by the CLI) | $0.05 / GB-month — example rate, same page | ≤ $1.00 (upper bound: 2 × 10 GB) |
| S3 Standard | 22 MB (18 object versions) | **not verified** (rate not readable on the S3 pricing page) | < $0.01 (*estimate*: 0.02 GB) |
| Data transfer out | small (API responses) | first 100 GB/month free — [EC2 on-demand pricing](https://aws.amazon.com/ec2/pricing/on-demand/) | $0 |
| NAT Gateway, Elastic IP, RDS | none (0 / 0 / not used) | — | $0 |
| **Total** | | | **≈ $14.3 per month at 24/7**; less in practice (lab sessions) |

Hidden charges to watch: public IPv4 hours, kept test volumes and snapshots, versioned S3 objects that are never expired, and an Elastic IP if one were allocated and left idle.

## 11. Cleanup checklist

Tested parts: the T5 test volume was created, attached, detached (`aws ec2 detach-volume`) on 2026-12-04; deletion was deferred on the owner's decision. Order:

1. `docker compose -f docker-compose.yml -f compose.aws.yaml down` on the instance (keep `/mnt/pubg-data` until backups are confirmed in S3).
2. `bash scripts/backup_pg.sh` one last time; `aws s3 ls s3://<bucket>/backups/postgres/`.
3. `aws ec2 terminate-instances --instance-ids i-0a52583fd325b9e87`.
4. `aws ec2 delete-volume` for `vol-07379544f7a798551` and the kept test volume `vol-063786c935f8a2fbe`; `aws ec2 delete-snapshot` for `snap-019dd6a7e93e280d2` and `snap-0ed20ce8f336d7271`.
5. Empty and delete the bucket (all versions): `aws s3 rm s3://<bucket> --recursive` then delete remaining versions, `aws s3 rb s3://<bucket>`.
6. Delete the security group, route tables, subnets, IGW and VPC (commands in [aws-evidence/README.md](aws-evidence/README.md) → *Teardown*).
7. Delete the GitHub release `models-2026-12-10` if the repository is archived; check the Learner Lab credit stops moving.

**Gap:** a full teardown has not been executed (the deployment is still needed for the demo), so steps 3–6 are documented, not tested.

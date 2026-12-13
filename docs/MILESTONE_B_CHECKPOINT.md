# PUBG Oracle — Milestone B technical checkpoint

CSE363 Cloud Computing · team of six · repository `xchan404/pubg-oracle`, branch `main` at commit `c06354d` · prepared 13 December 2026 · due 19 December 2026, 23:59.

This checkpoint answers the five Milestone B items of the project brief (section 7), in the brief's order. Each section states the requirement, what the repository shows, and the files and commands that prove it. Where the repository does not show something, the section says **not evidenced yet** and names what would evidence it. The local commands in sections 1 and 4 were run on 13 December 2026 on the operator laptop; AWS evidence comes from the dated files under `docs/aws-evidence/`.

**Table 1.** Four of the five items are fully evidenced; the gap is AWS console screenshots.

| Brief item | Status | Section |
|---|---|---|
| Working local multi-container system | evidenced (run 13 Dec 2026) | 1 |
| Initial Dockerfile and Compose file | evidenced (git history) | 2 |
| EC2 / VPC setup | evidenced (CLI output); console screenshots not evidenced yet | 3 |
| Vertical slice: create and retrieve | evidenced locally (13 Dec 2026) and on EC2 (4 Dec 2026) | 4 |
| Access restrictions and risks | listed with evidence | 5 |

## 1. A working local multi-container system

**Requirement.** The system runs locally as several cooperating containers.

**What the repository shows.** `docker-compose.yml` defines six services: `db` (PostgreSQL 16.16), `api` (FastAPI), `mcp` (MCP server), `scheduler`, `bot` and `caddy`, plus an on-demand `agent` profile. `compose.dev.yaml` is the local override: it publishes `api` and `mcp` on `127.0.0.1` only and switches Caddy off, so no domain or certificate is needed.

**Proof (run 13 December 2026).** [`scripts/evidence/local_vertical_slice.sh`](../scripts/evidence/local_vertical_slice.sh) starts `db`, `api` and `mcp` with throwaway secrets in a temporary env file, waits for the health checks, runs the slice in section 4 and removes the stack again. The full raw output is in [`docs/evidence/milestone-b-local-slice.txt`](evidence/milestone-b-local-slice.txt); its first steps, with the `Started` lines and two warnings about unset Telegram variables left out:

```text
### Sun Dec 13 13:16:28 UTC 2026 git c06354d
### 1. docker compose -p pubg-mb-check --env-file <temp>/local.env
       -f docker-compose.yml -f compose.dev.yaml up -d --build db api mcp
 Container pubg-mb-check-db-1 Healthy
 Container pubg-mb-check-api-1 Healthy
### 2. docker compose ps
NAME                  IMAGE                     STATUS                    PORTS
pubg-mb-check-api-1   pubg-mb-check-api         Up 26 seconds (healthy)   127.0.0.1:8000->8000/tcp
pubg-mb-check-db-1    postgres:16.16-bookworm   Up 32 seconds (healthy)   5432/tcp
pubg-mb-check-mcp-1   pubg-mb-check-mcp         Up 8 seconds (healthy)    127.0.0.1:8001->8001/tcp
### 3. GET http://127.0.0.1:8000/healthz
{"status":"ok"}  HTTP 200
```

`<temp>` replaces the local temporary folder path; the command is wrapped for width. `scheduler`, `bot` and `caddy` were not started in this local run: the slice does not need them, `bot` needs real Telegram credentials, and Caddy needs a domain. The full six-container stack on EC2 is in `docs/aws-evidence/tests/T2.md` (dated 4 December 2026).

## 2. The initial Dockerfile and Compose file

**Requirement.** The team's own Dockerfile and Compose file are in the repository.

**What the repository shows.**

**Table 2.** The container files have been in the repository since the first commit; dates from git.

| File | First commit | Latest change | Purpose |
|---|---|---|---|
| `Dockerfile` | `0828364`, 23 Aug 2026 | `0b7b481`, 10 Dec 2026 | one image for `api`, `bot`, `scheduler`, `mcp`, `agent`; multi-stage, runs as `appuser` |
| `docker-compose.yml` | `0828364`, 23 Aug 2026 | `4d3bae2`, 4 Dec 2026 | services, health checks, `restart: unless-stopped`, `depends_on` on healthy `db` |
| `compose.aws.yaml` | `ca79d93`, 26 Nov 2026 | `4d3bae2`, 4 Dec 2026 | AWS override: EBS bind mounts under `/mnt/pubg-data` |
| `compose.dev.yaml` | `8e17c8f`, 30 Nov 2026 | `8e17c8f` | local override used in section 1 |
| `.dockerignore` | `ca79d93`, 26 Nov 2026 | `0b7b481`, 10 Dec 2026 | keeps `.env`, sessions, data and docs out of the build |

Dates and hashes from `git log --diff-filter=A` (first) and `git log -1` (latest) on each file. The initial versions can be read with `git show 0828364:Dockerfile` and `git show 0828364:docker-compose.yml`. The measured effect of the multi-stage rebuild (image 2.98 GB to 2.61 GB) is in `docs/evidence/r6-improvements.md`.

## 3. Evidence of EC2 and VPC setup

**Requirement.** The EC2 instance and the VPC exist and are configured.

**What the repository shows.** AWS CLI commands and their outputs, dated 26 November 2026 unless stated, in `docs/aws-evidence/`.

**Table 3.** Every network and compute resource has an identifier and a CLI transcript.

| Resource | Identifier | Evidence file |
|---|---|---|
| VPC `10.0.0.0/16` | `vpc-07bd230cf1328deca` | `step1-networking.md` |
| Public subnet `10.0.1.0/24`, route to the IGW | `subnet-0e742c01aab0a7935` | `step1-networking.md` |
| Private subnet `10.0.2.0/24`, no IGW route | `subnet-02a53e2aed39f2343` | `step1-networking.md` |
| Internet Gateway | `igw-0c8ddefda9b81cb30` | `step1-networking.md` |
| Security group: 80/443 public, SSH from one /32 | `sg-0a3c55542b8ad80a4` | `step2-security-group.md`, `security-group.txt` (30 November) |
| EC2 t3.micro, Amazon Linux 2023, instance profile `LabInstanceProfile` | `i-0a52583fd325b9e87`, AMI `ami-0aacbf72109c53c0c` | `step3-ec2.md` |
| EBS 10 GiB gp3 at `/mnt/pubg-data` | `vol-07379544f7a798551` | `step4-ebs.md` |
| Stack deployed and verified on EC2 | — | `step6-deploy.md`, `step7-verify.md`, `deploy.txt` |

Later live re-checks (security-group rules, instance status, volumes) are in `docs/aws-evidence/tests/T7.md`, run on 10 December 2026.

**Not evidenced yet:** AWS console screenshots. The repository holds CLI output only. Screenshots of the VPC, subnets, route tables, security group and instance pages, taken in a running Learner Lab session, would add them.

## 4. A vertical slice: a request reaches the application and data is created and retrieved

**Requirement.** A user request reaches the application, and data can be created or retrieved.

**Path exercised.** The client calls `mcp`, which checks the Bearer token; `mcp` calls `api` (`PUT` and `GET /user/rules`, with the internal token and the caller's user id); `api` writes to and reads from PostgreSQL in `db`. Claude, Codex and the in-app agent use the same path.

**Proof (run 13 December 2026, same script as section 1).**

```text
### 4. POST /mcp without a token (expect 401)
HTTP 401
### 5. CREATE: tools/call set_alert_rule (Bearer token of user milestone-b)
{"jsonrpc":"2.0","id":2,"result":{"content":[...],"isError":false,
 "structuredContent":{"status":"created","rule":{"id":1,"user_id":"milestone-b",
 "name":"Milestone B check","item_keyword":"glacier","max_price_egp":7500.0,
 "min_profit_egp":0.0,"enabled":true,"created_at":"2026-12-13T13:17:22.344723",
 "updated_at":"2026-12-13T13:17:22.344723"}}}}
### 6. RETRIEVE: tools/call list_my_alert_rules
{"jsonrpc":"2.0","id":3,"result":{"content":[...],"isError":false,
 "structuredContent":{"user_id":"milestone-b","count":1,"rules":[{"id":1,
 "user_id":"milestone-b","name":"Milestone B check","item_keyword":"glacier",
 "max_price_egp":7500.0,"min_profit_egp":0.0,"enabled":true,
 "created_at":"2026-12-13T13:17:22.344723","updated_at":"2026-12-13T13:17:22.344723"}]}}}
### 7. the row in PostgreSQL (db container, psql)
 id |   user_id   |       name        | item_keyword | max_price_egp | enabled
----+-------------+-------------------+--------------+---------------+---------
  1 | milestone-b | Milestone B check | glacier      |          7500 | t
(1 row)
### 8. db publishes no host port
:0
```

`[...]` shortens the `content` text field, which repeats `structuredContent` word for word. Line breaks were added for width; nothing else was changed. The script ends with `docker compose down -v`, so the throwaway data is removed.

The same slice ran on EC2 over HTTPS on 4 December 2026 (create, read in PostgreSQL, delete): `docs/aws-evidence/postgres/07-mcp-write-to-postgres.md`.

## 5. Remaining access restrictions and technical risks

**Access restrictions (Learner Lab).**

**Table 4.** Six Learner Lab restrictions shape how the project is run and shown.

| Restriction | Effect | Evidence |
|---|---|---|
| No IAM users, roles or policies can be created | the workload uses the pre-built `LabInstanceProfile` / `LabRole`; `aws iam create-user` is denied | `docs/iam-permission-matrix.md` (10 Dec 2026) |
| `LabRole` cannot be narrowed | it allows more than the workload uses (`iam:ListUsers` succeeds) | `docs/iam-permission-matrix.md` |
| Session credentials expire | `aws sts get-caller-identity` returned `ExpiredToken` until new credentials were copied from *AWS Details* | run 13 Dec 2026 |
| The instance stops with the session; the public IP changes on restart | the domain stops answering until DuckDNS is updated (details below) | run 13 Dec 2026; `docs/DEMO-RUNBOOK.md` |
| The Pricing API is denied | the cost table uses the public AWS pricing pages | `docs/technical-report.md`, section 10 |
| SSH only from listed /32 addresses | `ssh` timed out from the laptop's current IP, as in T6c | run 13 Dec 2026 |

**State on 13 December 2026, 13:20 UTC.** `aws ec2 describe-instances` showed the instance `running` at `34.227.172.245`, but DuckDNS still returned `44.202.62.226` from the 10 December session, so `https://pubgoracle.duckdns.org/healthz` did not answer (curl status `000`). Pinned to the new address with `curl --resolve pubgoracle.duckdns.org:443:34.227.172.245`, it returned `{"status":"ok"}` with HTTP 200. The laptop's public IP was `196.137.16.84`, which is not in the port-22 rule (`196.155.70.181/32`, `196.132.12.112/32`; `aws ec2 describe-security-groups`).

**Technical risks (from `docs/technical-report.md`, section 9):**

- One t3.micro in one Availability Zone, no replication; the stack needs swap at runtime.
- The 8 GiB root volume is tight: a rebuild failed once with `No space left on device`.
- Database backups (`scripts/backup_pg.sh`) are manual; EBS snapshots of the running database are only crash-consistent.
- The DuckDNS record has to be updated by hand after every restart.
- The market analytics endpoints have no parsed dataset on the instance, so they return empty results or HTTP 503.
- The Telegram bot needs real Telegram credentials and restarts without them.
- All commits are under one member's git identities (`docs/CONTRIBUTIONS.md`).

**Not evidenced in this checkpoint:** the vertical slice on EC2 today. It needs the DuckDNS record updated and SSH (or a token) from an allowed address; the last live slice on EC2 is dated 4 December 2026 (`docs/aws-evidence/postgres/07-mcp-write-to-postgres.md`), and the last full live checks 10 December 2026 (`docs/evidence/test-matrix.md`).

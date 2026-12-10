# Contribution log — PUBG Oracle (CSE363)

Updated 2026-12-10 from `git shortlog -sne --all` and `git log`. Lead areas and student IDs are as given by the team.

## What git history shows

```text
$ git log --all --format='%an' | sort | uniq -c
     50 Mohamed Habib
     15 Mohamed Soliman
      3 Xchan
      6 oracle-dev
```

**Honest note.** All 74 commits in the repository were made under Mohamed Soliman's own identities (`Mohamed Habib`, `Mohamed Soliman`, the GitHub account `Xchan` for squash merges, and the early generic `oracle-dev`). No commit is authored by another team member, and the repository contains no file that records who did which task. The table below therefore lists, for each member, their **lead area** (as assigned by the team) and the **commits and evidence files that belong to that area**. It does **not** claim that the member authored those commits: git shows one author. The members' own contributions outside git (reviews, testing sessions, AWS console work, report writing) are **not verifiable from the repository** and must be added by the members themselves, with their own commits, before submission.

## Team, lead areas and the repository artefacts of each area

| Name | Student ID | Lead area | Area artefacts in the repo (commit SHA / evidence file) | Authored in git |
|---|---|---|---|---|
| Mohamed Soliman | 23101462 | Docker & deployment | `Dockerfile`, `docker-compose.yml`, `compose.aws.yaml`, `Caddyfile`; commits `8e17c8f` (Caddy HTTPS + internal MCP), `8489be0` (PostgreSQL `db` service), `e832268` (Caddy 403 fix), `4d3bae2` (PostgreSQL migration, PR #1); evidence `docs/aws-evidence/deploy.txt`, `docs/aws-evidence/postgres/` | yes — all 74 commits |
| Ahmed Ebrahem | 23102354 | AWS compute & networking | VPC/subnets/IGW/SG/EC2 evidence `docs/aws-evidence/step1-networking.md`, `step2-security-group.md`, `step3-ec2.md`, `security-group.txt` (commits `3256ab5`, `f3e3c06`); T6 network tests `docs/aws-evidence/tests/T6.md`, T6c `f609c49` | none (not verifiable) |
| Mahmoud Emad | 23101474 | Solution architect & researcher | `docs/architecture.svg`/`.png` (`9dcdead`, `ab51d62`), README architecture and engineering-decision section, `docs/decisions/` | none (not verifiable) |
| Kareem Mahmoud | 23101440 | Identity & storage | EBS and S3 evidence `docs/aws-evidence/step4-ebs.md`, `step5-s3.md`; S3 code `services/s3_store.py`; backups `scripts/backup_pg.sh` (`3a43ef8`, `957c93e`); T4/T5 `docs/aws-evidence/tests/T4.md`, `T5.md`; IAM matrix `docs/iam-permission-matrix.md` | none (not verifiable) |
| Youssef Ahmed Saad | 23101507 | Automation & cost | AWS CLI scripts `scripts/aws/*.sh` (`679e71a`, `cd6da51`, `e35b9b4`, `f80ce6d`); T7 `docs/aws-evidence/tests/T7.md`; cost table in `docs/technical-report.md` | none (not verifiable) |
| Ahmed Fadlallah | 22101408 | Testing & documentation | test suite `tests/` (e.g. `a08f822` market regression tests, `7eb58b2`); evidence `docs/aws-evidence/tests/`, `docs/evidence/test-matrix.md`; README, `docs/DEPLOYMENT.md`, `docs/technical-report.md` | none (not verifiable) |

**ID check:** an earlier README version listed Kareem Mahmoud with `22101408`; the team list of 2026-12-10 gives Kareem `23101440` and Ahmed Fadlallah `22101408`. This file uses the 2026-12-10 list; confirm before submission.

## AI assistance

AI tools were used and are declared: Cursor/Codex (scaffolding, refactoring, documentation) and Claude Code (PostgreSQL migration, evidence capture, final-gap fixes, December 2026). All outputs were checked by running the tests and the live commands recorded in the evidence files.

## How a member adds their own record

```bash
git config user.name "Their Real Name"
git config user.email "their@email"
# then commit their own work (e.g. a section of the report) so it appears in git shortlog
```

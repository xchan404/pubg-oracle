# Contribution log — PUBG Oracle (CSE363)

Updated 2026-12-10 from `git shortlog -sne --all` and `git log`. Lead areas and student IDs are as given by the team.

## What git history shows

```text
$ git log --all --format='%an' | sort | uniq -c
     50 Mohamed Habib
     33 Mohamed Soliman
      5 Xchan
      6 oracle-dev
$ git log --all --oneline | wc -l
94
```

**Honest note.** All 94 commits in the repository (all branches, counted on 2026-12-10) were made under Mohamed Soliman's own identities (`Mohamed Habib`, `Mohamed Soliman`, the GitHub account `Xchan` for squash merges, and the early generic `oracle-dev`). No commit is authored by another team member, and the repository contains no file that records who did which task. The table below therefore lists, for each member, their **lead area** (as assigned by the team) and the **commits and evidence files that belong to that area**. It does **not** claim that the member authored those commits: git shows one author. The members' own contributions outside git (reviews, testing sessions, AWS console work, report writing) are **not verifiable from the repository** and must be added by the members themselves, with their own commits, before submission.

## Team, lead areas and the repository artefacts of each area

| Name | Student ID | Lead area | Area artefacts in the repo (commit SHA / evidence file) | Authored in git |
|---|---|---|---|---|
| Mohamed Soliman | 23101462 | Docker & deployment | `Dockerfile`, `docker-compose.yml`, `compose.aws.yaml`, `Caddyfile`; commits `8e17c8f` (Caddy HTTPS + internal MCP), `8489be0` (PostgreSQL `db` service), `e832268` (Caddy 403 fix), `4d3bae2` (PostgreSQL migration, PR #1); evidence `docs/aws-evidence/deploy.txt`, `docs/aws-evidence/postgres/` | yes — all 94 commits (all branches, counted 10 December 2026) |
| Ahmed Ebrahem | 23102354 | AWS compute & networking | VPC/subnets/IGW/SG/EC2 evidence `docs/aws-evidence/step1-networking.md`, `step2-security-group.md`, `step3-ec2.md`, `security-group.txt` (commits `3256ab5`, `f3e3c06`); T6 network tests `docs/aws-evidence/tests/T6.md`, T6c `f609c49` | none (not verifiable) |
| Mahmoud Emad | 23101474 | Solution architect & researcher | `docs/architecture.svg`/`.png` (`9dcdead`, `ab51d62`), README architecture and engineering-decision section, `docs/decisions/` | none (not verifiable) |
| Kareem Mahmoud | 23101440 | Identity & storage | EBS and S3 evidence `docs/aws-evidence/step4-ebs.md`, `step5-s3.md`; S3 code `services/s3_store.py`; backups `scripts/backup_pg.sh` (`3a43ef8`, `957c93e`); T4/T5 `docs/aws-evidence/tests/T4.md`, `T5.md`; IAM matrix `docs/iam-permission-matrix.md` | none (not verifiable) |
| Youssef Ahmed Saad | 23101507 | Automation & cost | AWS CLI scripts `scripts/aws/*.sh` (`679e71a`, `cd6da51`, `e35b9b4`, `f80ce6d`); T7 `docs/aws-evidence/tests/T7.md`; cost table in `docs/technical-report.md` | none (not verifiable) |
| Ahmed Fadlallah | 22101408 | Testing & documentation | test suite `tests/` (e.g. `a08f822` market regression tests, `7eb58b2`); evidence `docs/aws-evidence/tests/`, `docs/evidence/test-matrix.md`; README, `docs/DEPLOYMENT.md`, `docs/technical-report.md` | none (not verifiable) |

**Student IDs:** confirmed by the team on 2026-12-10.

**Commit SHAs** in the table are commits on the feature branches (`postgres-migration`, `final-gaps`, `azure-bonus`), which are kept on GitHub; `main` received them as squash merges: PR #1 `4d3bae2`, PR #2 `bdbfa5c`, PR #3 `1949915`, PR #4 `0b7b481`, PR #5 `e10ef4d`.

## AI assistance

AI tools were used and are declared: Cursor/Codex (scaffolding, refactoring, documentation) and Claude Code (PostgreSQL migration, evidence capture, final-gap fixes, December 2026). All outputs were checked by running the tests and the live commands recorded in the evidence files.

## How a member adds their own record

```bash
git config user.name "Their Real Name"
git config user.email "their@email"
# then commit their own work (e.g. a section of the report) so it appears in git shortlog
```

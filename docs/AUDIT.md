# Azure Bonus â€” Audit against the announcement

Date: 5 December 2026. Branch `azure-bonus`, base commit `b9cc56e`, working tree only
adds files listed below. Report: `docs/azure-evidence/report.pdf` (**6 A4 pages**;
rendered from `report.html`; `pdfinfo` unavailable here, counted with `pypdf`).
Subscription `****818e`, tenant `****aaed`; no secrets in the repo (scan below).
The owner's software-engineering book references do **not** govern this ops report;
the authority used is the CSE363 bonus announcement itself.

## TA requirements (5 marks) â€” one row each

| # | Requirement | Report coverage (section / page) | Evidence file | Status |
|---|---|---|---|---|
| 1 | **Compute & deployment**: Azure Linux VM; justify VM size, OS, region; functional app in Docker; reachable from a browser | Â§1 p1, Â§3 p2 (size/OS/region justification + found constraints), Â§4 p2, Â§6 p3, Â§7 p3 | `step3/vm-create.txt`, `step3/deploy.txt`, `step3/https-checks.txt`, `step3/api-sample.txt`, `screenshots/landing.png`, `docker-compose.yml`, `compose.azure.yaml`, `Dockerfile`, `scripts/azure/01..03*.sh`, `deploy-app.sh` | **OK** |
| 2 | **Networking & security**: VNet public + private subnets; NSG appropriate inbound; only necessary traffic, restricted admin; VNet/NSG vs AWS VPC/Security Groups | Â§5 p3 (rules + reasons; subnets; admin /32; deny 4000), Â§11 p5, `COMPARISON.md` Â§2 / six-axis Â§2 | `step2/network.txt`, `inventory.txt`, `scripts/azure/01-network.sh` | **OK** |
| 3 | **Storage & persistence**: managed disk attached + used; snapshot + data recovery; Storage Account + Blob container; upload & retrieve; secure temporary access with SAS | Â§8 p4 (disk/snapshot/restore + marker + SHA-256), Â§9 p4 (private Blob + SAS table), Â§1 p1 | `step4/disk-create.txt`, `step4/snapshot-restore.txt`, `step4/post-loss-state.txt`, `step4/restore-fstab.txt`, `step5/storage-create.txt`, `step5/blob-upload.txt`, `step5/sas.txt`, `scripts/azure/03-disk.sh`, `08-snapshot-demo.sh`, `04-storage.sh`, `07-sas-demo.sh` | **OK** |
| 4 | **Identity & CLI**: RBAC; least-privilege role; â‰¥3 `az` ops across â‰¥2 services; purpose of each command | Â§10 p5 (identity + one role + allowed/denied + pg_dump), `docs/AZURE-CLI-COMMANDS.md` (every command + purpose; nothing invented), `scripts/azure/` | `step6/rbac.txt`, `step6/rbac-proof.txt`, `step6/pg-backup.txt`, `step6/install-az.txt`, `scripts/azure/05-rbac.sh`, `09-rbac-proof.sh`, `scripts/azure_pg_backup.sh` | **OK** |
| 5 | **Comparison AWS vs Azure, 6 axes**, with our technical observations | Â§11 p5 **six-axis** + `COMPARISON.md` full table + six-axis + shared + practical notes | `docs/aws-evidence/README.md`, `docs/azure-evidence/COMPARISON.md`, `COST.md`, `inventory.txt`, `step1..step6` | **OK** (was **WEAK**; restructured to six named axes with real observations; also fixed stale `$7.25`â†’`$7.24`, `7.2`â†’`7.24`, image alias) |
| 6a | **Technical report 4â€“6 pages** | 6 A4 pages, print-ready HTML + PDF | `report.pdf`, `report.html` | **OK** |
| 6b | **Architecture diagram** of resources + relationships | Â§4 p2 Figure 1; generated; all 11 resources + arrows + legend | `architecture-azure.png`, `scripts/azure/draw_architecture.py` | **OK** (see C-caveat: not re-viewable here) |
| 6c | **Screenshots** | Â§7 p3 app screenshot + `SCREENSHOTS.md` 12-screen checklist + real `screenshots/` | `screenshots/landing.png`, `screenshots/dashboard.png`, `step3/https-checks.txt`, `SCREENSHOTS.md` | **OK for in-report app shots; portal shots = GAP (see C2)** |
| 6d | **Source code + Docker config + Azure CLI commands** | repo `azure-bonus`; `scripts/azure/`; `docs/AZURE-CLI-COMMANDS.md` | `main.py`, `Dockerfile`, `docker-compose.yml`, `compose.azure.yaml`, `compose.aws.yaml`, `Caddyfile`, `scripts/azure/*.sh` | **OK** |
| 6e | **Demo video 5â€“8 min** of deployed app + services | `VIDEO-SCRIPT.md` (rewritten, real commands, 8 scenes, timing, [LIVE], pre-recording, last scene deallocate, if-it-fails note) | `docs/azure-evidence/VIDEO-SCRIPT.md` | **script OK; video itself = GAP (user-only, not recordable here)** |
| cost | avoid unnecessary charges; clean up after demonstration | Â§3 p2 + Â§12 p6, `COST.md`, running vs deallocated, `az vm deallocate`, `cleanup-azure.sh` **prepared, NOT run** | `COST.md`, `step1/retail-prices-2026-12-05.json`, `step3/deallocate.txt`, `scripts/azure/cleanup-azure.sh` | **OK** |

## Task A checklist (mechanical)

| A | Check | Result |
|---|---|---|
| A1 | Page count 4â€“6 | **6** (rendered with Edge, counted `pypdf`; no edit pushed it over) |
| A2 | VM size + OS + region each have a stated justification | Â§3 p2 + Â§2 p1 + `PLAN.md`; Spain Central fallback finding documented (no B-series in 3 of 5 regions; provider registration; quota) |
| A3 | Docker compose in repo + containers healthy + app reached from browser | `docker-compose.yml` + `compose.azure.yaml` + `Dockerfile`; `step3/deploy.txt` shows `Healthy` db/api/mcp + `Up` caddy; `step3/https-checks.txt` 200s; `screenshots/landing.png` |
| A4 | VNet BOTH subnets + what runs in each; NSG rules listed with reason; admin SSH restricted or honest | Â§5 p3 + `COMPARISON.md`; `snet-public`=VM; `snet-private`=empty intentionally; SSH key-only `/32` + deny; `inventory.txt` |
| A5 | VNet/NSG â†” VPC/SG mapping explicit incl. real differences (stateful, subnet-or-NIC vs ENI, priorities, deny) | Â§11 p5 axis 2 + `COMPARISON.md` Â§2 + six-axis Â§2; examples from our run |
| A6 | Managed disk attached + data written; snapshot; restore disk attached; marker + SHA-256 matched; Blob private; byte-identical; SAS allow/deny/expiry | Â§8 Â§9 p4 + `step4/*` + `step5/*`; sha `bdb19517â€¦e9fb6`; 409/403/200/403; byte-identical |
| A7 | RBAC role + scope + why least privilege; container-scope failure recorded + account fallback; allowed + denied call | Â§10 p5 + `step6/rbac.txt` + `step6/rbac-proof.txt`; `MissingSubscription`; `AuthorizationFailed` on listKeys + `az group show`; allowed upload + pg_dump |
| A8 | Every `az` command listed with one-line purpose; â‰¥3 ops across â‰¥2 services; `docs/AZURE-CLI-COMMANDS.md` if missing; masked | **created `docs/AZURE-CLI-COMMANDS.md`**; â‰¥3 across `vm/network/storage/role/group/disk/snapshot/provider/policy/account/ad`; flags match `az <cmd> --help` + scripts; IDs masked |
| A9 | Six axes as separate parts, each with our own observation; not definitions-only; â‰¤6 pages | Â§11 p5 + `COMPARISON.md` six-axis; axes named exactly; real numbers/errors/prices from `step1..step6` + `COST.md`; **6 pages** |
| A10 | Cost running vs deallocated + cleanup plan | Â§12 p6 + `COST.md` + `COMPARISON.md`; ~$42.94 / ~$7.24; `az vm deallocate` vs `az vm stop`; `az group delete` script **not run** |
| A11 | Diagram shows all resources + relationships; labels correct | source-verified: VNet, `snet-public`/`snet-private`, `nsg-public`/`nsg-private`, `vm-pubg-oracle`, `pip-pubg-oracle`, OS disk, `disk-pubg-data`, snapshot, `disk-pubg-restore`, storage account + `backups`, identity + role, Caddyâ†’apiâ†’db, SAS; corrected 409 + account-scope labels. **Caveat: cannot re-render-view here.** |
| Fixes | Fix GAP/WEAK from existing evidence; no new fabricated evidence | six-axis rewrite; `docs/AZURE-CLI-COMMANDS.md`; VIDEO-SCRIPT rewrite; `07-sas-demo.sh` 403â†’**409**; cost `7.25`/`7.2`â†’**7.24**; image alias; `az vm stop`â‰ `deallocate`. **No new evidence files created.** |

## Task B â€” deliverables package

`git ls-files` on `azure-bonus`. **Present:** source code (`main.py`, etc.), `Dockerfile`,
`docker-compose.yml` + `compose.azure.yaml` + `compose.aws.yaml`, `Caddyfile`,
`scripts/azure/` (+ `azure_pg_backup.sh`) with every `az` command, `docs/azure-evidence/`,
`report.pdf`, `architecture-azure.png`, `COMPARISON.md`, `COST.md`, `README.md`,
`docs/AZURE-CLI-COMMANDS.md`, `AUDIT.md`. **README links resolve** (root + evidence;
checked `Test-Path`). `cleanup-azure.sh` present, not run. **Missing-from-repo (user
must produce):** the recorded **video**, **12 portal screenshots** (`screenshots/portal/`),
and **Canvas submission**. **Not missing from repo:** Azure CLI list, Docker config,
source, evidence, report, diagram, comparison, cost.
**Secret re-scan:** no `subscription/tenant` GUIDs unmasked, no `AccountKey`, no full
SAS `sig`, no `BEGIN â€¦ PRIVATE KEY`, no `.env` contents. `.env` on VM mode 600; no keys
committed. The two untracked `docs/evidence/mcp-*.txt` (AWS 401 proofs) are **untouched**
and **not** added. (A third untracked `docs/evidence/capture-preflight.txt`, AWS-side MCP/`/healthz` preflight, appeared untracked; it is **not** mine, **not** added, **not** deleted.) **SUBMISSION BUNDLE** in Task D below.

## Task C â€” VIDEO-SCRIPT

Rewritten (`docs/azure-evidence/VIDEO-SCRIPT.md`, ~7 min within 5â€“8). Every command
backed by `scripts/azure/`, evidence, or standard `az`/shell actually run; **no invented
flags**; names real; **[LIVE]** marks VM-required; pre-recording (`az login`,`az vm
start`, re-read IP, `/health` 200 **before** recording, note IP may change / static
here); 8 scenes with timestamp + on-screen + exact command + narration (narration style
kept); **last filmed scene = `az vm deallocate` + status + $42.94/$7.24**; "if something
fails while recording" note; nothing deleted; `cleanup` not run. `SCREENSHOTS.md`
updated consistently (12 screens, ordered names, capture/verify rules, INDEX).

## Task C2 â€” portal screenshots (you take them)

**Not completed by the agent.** Conditions per instructions: only after Mohamed has run
`az login` and said the VM is started. **This environment cannot read/view images**
(system notice), so step 4 "VERIFY each image â€¦ reject blank/wrong/loading" cannot be
satisfied; **no live Azure Portal session is guaranteed** (step 6 â†’ stop and tell
Mohamed); **no screenshots were produced and none are faked**; `screenshots/portal/`
not created. `SCREENSHOTS.md` lists the 12 blades + proof + ordered names + masking.
**Needs Mohamed:** sign in to `portal.azure.com`, VM running, then (agent can drive
Edge **only if** a verified session + image verification is possible in this
environment; otherwise Mohamed captures them), then `screenshots/portal/INDEX.md`.

## Verification I ran myself (this pass)

- Re-rendered `report.pdf` (fresh name to avoid Edge cache); **6 pages**; six axes present; page-1 structure intact.
- Secret scan repo (excl `.git`): **clean**; `U+FFFD` scan of my deliverables: **clean** (only unrelated raw scraped CSVs flagged, untouched).
- README link check root + `docs/azure-evidence/README.md`: **all resolve**.
- `az <cmd> --help` checked for `az policy assignment list`, `az provider register`, NSG `--destination-port-ranges`, container `--auth-mode`, SAS `--https-only`. **No invented flags.**
- Evidence existence checks for every cited `step*` file + PNGs + compose + Dockerfile.
- Git: reset local-only unpushed commits accidentally created by a failed reviewer
  subagent back to `origin/azure-bonus` `b9cc56e`; restored the two untracked
  `docs/evidence/mcp-*.txt` untouched; **commit only my changed files**; no force push;
  `main` + AWS untouched; **nothing in Azure deleted**.

## Own verification vs. independent review

I did the mechanical gate + self-checks above. The **four-reviewer round could not
run**: every subagent returned `Free usage limit reached`. Per your instruction, no
review was performed. Gaps that remain are only **user-only** items (video, portal
screenshots, Canvas, `az login`, VM start/stop, `az group delete` decision) and the
**cannot-view-images** limit.

## Current reality (this session)

Assumed state for this task = VM **deallocated**; nothing live reachable. **Reality:**
my previous turn (your "do that") started the VM and it is **RUNNING** (`PowerState/
running`); my last health check saw a **502** then app was still coming up; **this
task did not reach it again**. Per this instruction I **did not** start/stop it again.
You said don't start/stop unless you tell me; **say the word to run `az vm deallocate`.**
IP re-read in pre-recording; public IP currently `158.158.53.29`, FQDN stable.

## Capture & Verification Addendum (2026-12-05, Final Session)

- **Step 2b verified live:** `/etc/fstab` mounts `/dev/disk/azure/scsi1/lun0` at `/data` and `/dev/disk/azure/scsi1/lun1` at `/restore` (both `nofail`, no UUID entries); `sudo mount -a` exited `0`; `/restore/backups/marker.txt` SHA-256 `bdb19517530d0bcda2f9c7a758fa6e4f788df03fb3003d93147394f2270e9fb6`; `GET /health` returned `200` with `model_loaded=true` and `db`/`api`/`mcp`/`caddy` healthy. `report.pdf` verified at `6` pages (`pypdf`) and already includes the duplicate ext4 UUID explanation.
- **Step 3 completed (`12/12` PNGs):** Captured and visually + DOM verified all 12 Azure Portal screenshots at `1920x1080` in `docs/azure-evidence/screenshots/portal/` (`01-resource-group.png` through `12-deallocated.png`), with paired masked `.txt` DOM dumps and `INDEX.md`. Subscription ID, Tenant ID, and account email masked.
- **Step 4 & Step 5 completed:** Recorded live CLI, SSH, HTTPS app, and `az vm deallocate` scenes + assembled `artifacts/video/azure-demo.mp4` (`398.18s` / `6.64 min`, `1920x1080`, H.264 + AAC, `10,793,401` bytes) with burned-in RTL Egyptian Arabic captions (`artifacts/video/azure-captions.ass`); 12 extracted verification frames checked (all non-blank, masked).
- **VM final state & NSG:** `allow-ssh-admin-ip` already matched current IP `196.155.70.181/32` (no NSG change needed). Final filmed `az vm deallocate` completed and `az vm show -d` confirmed `PowerState`: **`VM deallocated`**. `cleanup-azure.sh` was NOT run so evidence survives until grading.

## Report & Architecture Diagram Redo Addendum (2026-12-05)

- **Architecture diagram (`docs/azure-evidence/architecture-azure.svg` + `architecture-azure.png`):** Rebuilt via `scripts/azure/draw_architecture.py` (`2960x2000` at 2x scale) and visually verified: fixed UUID claim to show `/dev/disk/azure/scsi1/lun0 -> /data` and `/dev/disk/azure/scsi1/lun1 -> /restore` (`nofail`) due to identical ext4 UUID on snapshot restore; removed all label/border overlaps; added explicit directional arrows (`Browser/MCP -> pip -> nsg -> vm -> caddy -> api/mcp -> db`, `VM identity -> RBAC -> Storage`, `Read-only SAS`, `LUN 0`/`LUN 1`); documented `snet-private` accurately as reserved/empty with PostgreSQL inside `vm-pubg-oracle`.
- **Technical report (`docs/azure-evidence/report.html` + `report.pdf`):** Rewritten and rendered via Edge Playwright to **5 A4 pages** with numbered footers (`Page 1 of 5`–`Page 5 of 5`) and **0** `U+FFFD` replacement characters. Keeps exact header `Mohamed Habib (xchan404)`; documents duplicate-UUID LUN mount fix, Azure CLI command summary across 6 services, all 6 required AWS vs Azure comparison axes, cost analysis, verified status of all `12/12` portal screenshots and the `6m 38s` demo video, and visual inspection across all 5 rendered page images.

# Video script (5–8 minutes)

Target length: **~7 minutes** (hard window 5–8). Record at 1080p, browser + one
terminal visible. The VM must be running **before** recording (see pre-recording).
Commands tagged **[LIVE]** need the VM up and SSH-able; everything else is local.
No `az login`, no VM start/stop, no recording can be done by the agent.

**Do not show:** keys, `.env`, SSH private key, full SAS token (only `sig****`),
full subscription/tenant ID (mask), any password. SAS is short-lived; still mask it.

**Shells:** `az` works in PowerShell or Git Bash. In PowerShell, keep JMESPath in
**single quotes**. Examples here use bash. On Windows SSH, `sudo` exists on the VM.

**Names (real):** RG `rg-pubg-oracle-azure`, VM `vm-pubg-oracle`, VNet `vnet-pubg`,
subnets `snet-public`/`snet-private`, `nsg-public`/`nsg-private`, IP `pip-pubg-oracle`
`158.158.53.29`, FQDN `pubg-oracle-az.spaincentral.cloudapp.azure.com`, disk
`disk-pubg-data`, `disk-pubg-restore`, snapshot `snap-pubg-data-20261205T135716Z`,
storage `stpubgoraclebonus7c4e`, container `backups`, admin `azureuser`, key
`~/.ssh/pubg-oracle-azure`. Nothing here is invented; see `scripts/azure/`.

## Pre-recording (NOT filmed)

```bash
az login                                   # Mohamed; agent does not run this
az vm start -g rg-pubg-oracle-azure -n vm-pubg-oracle          # real; start it
# wait for PowerState/running, then ~60 s for restart:unless-stopped containers
az vm get-instance-view -g rg-pubg-oracle-azure -n vm-pubg-oracle \
  --query 'instanceView.statuses[?starts_with(code,`PowerState/`)].code' -o tsv
```
Read the new public IP and use it for SSH; confirm app answers **200 BEFORE recording**:
```bash
az network public-ip show -g rg-pubg-oracle-azure -n pip-pubg-oracle --query ipAddress -o tsv
az vm list-ip-addresses -g rg-pubg-oracle-azure -n vm-pubg-oracle -o table
curl -s -o /dev/null -w '%{http_code}\n' https://pubg-oracle-az.spaincentral.cloudapp.azure.com/health   # expect 200
```
**IP may change after deallocate** generally; on this VM the public IP is **Standard
static**, so it is unchanged, but re-read it above and update any SSH/URL accordingly.
App URL uses the stable FQDN. Open tabs: resource group, app URL, storage container,
terminal in repo root. Have `docs/azure-evidence/architecture-azure.png` and
`COMPARISON.md` ready. Have `step5/sas.txt` ready in case the live SAS demo is slow.

## 1. Intro + architecture — 0:00–0:40

**On screen:** title card, then `docs/azure-evidence/architecture-azure.png`, then
resource group `rg-pubg-oracle-azure`.
**Command:** none. (Real portal screenshots are in `docs/azure-evidence/screenshots/portal/`.)
**Narration:** "This is **pubg-oracle**: PostgreSQL, FastAPI, MCP and Caddy in Docker,
now on Azure. One resource group holds **11 resources**, all tagged
`project=cse363-bonus owner=student`. Spain Central because, of the five regions this
student subscription allows, only `spaincentral` and `denmarkeast` offer B-series;
we chose the cheapest adequate VM `Standard_B2als_v2`, 4 GiB, Ubuntu 24.04. The
diagram shows VNet, subnets, NSG, VM, managed disk, snapshot, restore disk, storage
account, Blob container and managed identity."

## 2. VM + Docker — 0:40–1:35 **[LIVE]**

**On screen:** portal VM **Overview** (`Standard_B2als_v2`, Running, static IP, DNS,
system-assigned identity), then SSH, then containers, then app in browser.
**Commands (all real):**
```bash
az vm list -d -g rg-pubg-oracle-azure -o table                       # [LIVE] VM running
ssh -i ~/.ssh/pubg-oracle-azure azureuser@158.158.53.29              # [LIVE] key-only SSH (use re-read IP)
lsblk
df -h /data /restore
cd ~/pubg-oracle
sudo docker ps                                                       # [LIVE] 4 containers
sudo docker compose -f docker-compose.yml -f compose.azure.yaml ps   # [LIVE]
```
Open `https://pubg-oracle-az.spaincentral.cloudapp.azure.com/`. 
**Narration:** "One Ubuntu VM, size `Standard_B2als_v2`, key-only SSH restricted to my
IP. `docker ps` shows **db, api, mcp, caddy**. The database publishes no port; only
Caddy serves 80/443. The data disk is `/data`, restored disk `/restore`. App reached
from a browser over HTTPS."

## 3. Networking & security — 1:35–2:25 **[LIVE]**

**On screen:** `vnet-pubg`, `snet-public`, `snet-private`, `nsg-public`, `nsg-private`.
**Commands:**
```bash
az network vnet show -g rg-pubg-oracle-azure -n vnet-pubg -o json                # 10.20.0.0/16
az network vnet subnet list -g rg-pubg-oracle-azure --vnet-name vnet-pubg -o table
az network nsg rule list -g rg-pubg-oracle-azure --nsg-name nsg-public -o table  # [LIVE]
az network nsg rule list -g rg-pubg-oracle-azure --nsg-name nsg-private -o table
```
**Narration:** "VNet `10.20.0.0/16`; `snet-public` `10.20.1.0/24` runs the VM;
`snet-private` `10.20.2.0/24` has no public IP, denies Internet and is intentionally
empty. `nsg-public`: **80 and 443 from Internet, 22 from my admin IP /32 only**, and
explicit **deny all inbound at 4000**; key-only SSH. `nsg-private`: **5432 only from
`10.20.1.0/24`**, deny Internet. 5432/8000/8001 are verified closed from outside.
Azure **NSG is stateful** and attaches to a subnet or NIC — like an AWS security group
but with **priorities** and explicit deny; VNet maps to **VPC**. (Nothing here is open
to the world on SSH.)"

## 4. Managed disk + snapshot + restore — 2:25–3:20 **[LIVE]**

**On screen:** VM Disks (LUN 0 `disk-pubg-data`, LUN 1 `disk-pubg-restore`), then
snapshot in portal, then terminal marker + SHA-256.
**Commands:**
```bash
lsblk
findmnt /data /restore
sudo cat /restore/backups/marker.txt                 # marker that survived snapshot
sudo sha256sum /restore/backups/marker.txt           # matches pre-snapshot sha256
az snapshot list -g rg-pubg-oracle-azure -o table    # [LIVE] snap-pubg-data-... Succeeded
```
Portal: `disk-pubg-data`, `snap-pubg-data-20261205T135716Z`, `disk-pubg-restore` LUN 1.
**Narration:** "`disk-pubg-data` 4 GiB StandardSSD at `/data`, `nofail`. I wrote a
**marker file and a marker DB row**, took a snapshot, **dropped the table and deleted
the file** on the live disk, created `disk-pubg-restore` **from the snapshot**, attached
LUN 1, mounted `/restore`. Marker is back; **SHA-256 matches** `bdb19517…e9fb6`; the
temp DB check ran on a separate `--network none` container. `/restore` mounts by stable
LUN path because the restored disk keeps the same ext4 UUID."

## 5. Blob Storage + SAS — 3:20–4:20 **[LIVE]**

**On screen:** `stpubgoraclebonus7c4e`, `backups` (private), settings, then SAS test.
**Commands:**
```bash
az storage blob list -c backups --account-name stpubgoraclebonus7c4e [--auth-mode key]   # [LIVE]
bash scripts/azure/06-storage-demo.sh        # upload + download + sha256 identical
# SAS (read-only, expiry; token printed MASKED only):
bash scripts/azure/07-sas-demo.sh            # [LIVE] 200 / 409 / 403 / 403, then sleep 130
# faster on-camera: cat the already-captured proof
cat docs/azure-evidence/step5/sas.txt
```
**Narration:** "StorageV2 `Standard_LRS`, **TLS 1.2, public blob access off**, private
`backups`. Upload + download **byte-identical**. A **read-only SAS**: **GET 200 with
SAS**, **GET without SAS → 409**, **PUT with read-only SAS → 403**, **GET after expiry
→ 403** (script waits 130 s; masked). SAS == AWS presigned URL." `07` uses
`az storage blob generate-sas --permissions r --https-only --expiry ...`. (No token shown.)

## 6. RBAC + Azure CLI + backup — 4:20–5:15 **[LIVE]**

**On screen:** IAM → **Storage Blob Data Contributor**; then VM identity allowed + denied.
**Commands:**
```bash
az vm show -g rg-pubg-oracle-azure -n vm-pubg-oracle --query identity.principalId -o tsv   # principal
az role assignment list --assignee <PRINCIPAL> --all -o table                              # one role
# proof runs ON the VM with az login --identity inside 09:
scp scripts/azure/09-rbac-proof.sh azureuser@158.158.53.29:/tmp/                            # [LIVE]
ssh -i ~/.ssh/pubg-oracle-azure azureuser@158.158.53.29 'bash /tmp/09-rbac-proof.sh'       # [LIVE]
# backup:
STG=stpubgoraclebonus7c4e bash scripts/azure_pg_backup.sh                                  # [LIVE] pg_dump -> Blob
```
**Narration:** "**system-assigned managed identity**, no keys on disk, `az login
--identity`. Exactly one role: **Storage Blob Data Contributor**, at **storage-account
scope** (container scope returned `MissingSubscription`, recorded). **Allowed:** upload
blob. **Denied:** `az storage account keys list` and `az group show` →
**AuthorizationFailed**. Real **pg_dump** uploaded. See `docs/AZURE-CLI-COMMANDS.md`:
≥3 CLI ops across ≥2 services (`vm`, `network`, `storage`, `role`, `group`, `disk`,
`snapshot`, `provider`, `policy`, `account`…), each with purpose."

## 7. AWS vs Azure (short) — 5:15–5:45

**On screen:** `docs/azure-evidence/COMPARISON.md` six-axis table.
**Command:** `cat docs/azure-evidence/COMPARISON.md | head -60`. (Real local file.)
**Narration:** cite **our real numbers**, not textbook. Six axes, one sentence each:
- **Compute:** EC2 `t3.micro` 1 GiB vs `Standard_B2als_v2` 4 GiB; Spain Central forced (no B-series in 3 allowed regions).
- **Networking/security:** VPC/SG vs VNet/NSG; **NSG stateful + priorities + explicit deny**; same DB-not-published; static IP vs auto-IP + DuckDNS; no NAT.
- **Storage:** EBS gp3 + snapshot + S3 presigned vs managed disk + snapshot + private Blob + SAS; **409/403** results.
- **IAM:** instance IAM vs **managed identity + one role**; **Owner can't write Blob**; container-scope rejected.
- **Pricing/resource mgmt:** **`az vm stop` billed vs `az vm deallocate`**; **$42.94 running / $7.24 idle**; one RG; tagged; vs AWS baseline.
- **Ease of deployment/admin:** CLI + reproducible scripts; provider registration; SKU/region checks; stable DNS; `az login --identity`; same Compose; two hiccups recorded.

## 8. LAST SCENE — deallocate + cost — 5:45–7:00 **[LIVE]**

**On screen:** filmed `az vm deallocate`, then VM status **Deallocated**.
**Commands (real; exactly what `scripts/azure/cleanup` + `COST.md` say; NOT cleanup):**
```bash
az vm deallocate -g rg-pubg-oracle-azure -n vm-pubg-oracle          # [LIVE] filmed
az vm get-instance-view -g rg-pubg-oracle-azure -n vm-pubg-oracle \
  --query 'instanceView.statuses[?starts_with(code,`PowerState/`)].code' -o tsv   # PowerState/deallocated
az vm list -d -g rg-pubg-oracle-azure -o table                      # VM deallocated
```
**Narration:** "Finally I **deallocate**, not `az vm stop`: compute stops billing; the
static IP, **three disks, snapshot and storage stay**. **~$42.94/month running vs
~$7.24/month deallocated** (~$0.0539/hour; retail prices 5 Dec 2026; `COST.md`).
`az group delete` cleanup script `scripts/azure/cleanup-azure.sh` exists but is **not
run**; `docs/azure-evidence/` remains. Nothing was deleted."

## If something fails while recording

Stop recording. Do **not** fake output or evidence. Check `az vm list -d`, re-read the
IP, confirm `/health` returns **200**, wait ~60 s for `restart:unless-stopped`, then
restart that scene. If `az login --identity` fails on the VM, confirm the VM is started
and `az login --identity` is used **on the VM**. If a `az` flag errors, run
`az <cmd> --help` and use only shown flags. If you cannot verify a claim, say so on
screen rather than inventing it. After recording, run the **last scene** `az vm
deallocate` for real. Ask Mohamed before any `az group delete`.

## Checklist after recording

- [ ] Video is **5–8 minutes**; shows URL, portal, `docker ps`, NSG, disk/snapshot, Blob+SAS, RBAC.
- [ ] No key, SAS token, password, `.env`, or full subscription/tenant ID visible.
- [ ] Last scene shows `az vm deallocate` → **PowerState/deallocated**.
- [ ] Narration says ~$42.94 running / ~$7.24 idle; cleanup not run.
- [ ] VM actually deallocated after; upload to Canvas with `report.pdf`.

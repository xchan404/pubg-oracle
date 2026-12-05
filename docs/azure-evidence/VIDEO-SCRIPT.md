# Video script (5–8 minutes)

Target length: **7 minutes**. Record at 1080p with the browser and one terminal visible.
Do not show terminal history that contains keys; the `.env` is never printed by the
scripts, and the SAS token is only shown masked. Blur/crop the subscription ID in the
portal if it appears.

## Before recording

```bash
az login
az account show --query '{name:name,state:state}' -o table
az vm start -g rg-pubg-oracle-azure -n vm-pubg-oracle
# wait until: PowerState/running, then ~60 s for the restart:unless-stopped containers
# /data and /restore mount from /etc/fstab automatically (nofail)
az vm get-instance-view -g rg-pubg-oracle-azure -n vm-pubg-oracle \
  --query 'instanceView.statuses[?starts_with(code,`PowerState/`)].code' -o tsv
```

Open these tabs in advance: the resource group, the live site, the storage container, and
a terminal in the repository root.

## 0:00–0:40 — What this is

Show the resource group **rg-pubg-oracle-azure**. Point at the tags
`project=cse363-bonus` and `owner=student`, and at the 11 resources.

> "This is the same four-service app as the AWS deployment: PostgreSQL, FastAPI, MCP and
> Caddy. It runs in Spain Central because the student subscription only offers B-series
> VMs in two of its five allowed regions."

## 0:40–1:45 — Network and NSG

Open the VNet, then `nsg-public` inbound rules.

> "The VNet is 10.20.0.0/16. The VM is in the public subnet; the private subnet has no
> public IP and denies Internet. Port 80 and 443 are open to everyone. SSH is open only
> from my current public IP /32. Everything else is denied at priority 4000."

Show `nsg-private`: 5432 only from 10.20.1.0/24.

## 1:45–2:45 — VM and stack

VM overview: size `Standard_B2als_v2`, Ubuntu 24.04, system-assigned identity. Disks:
OS disk, data disk LUN 0, restore disk LUN 1.

In the terminal:

```bash
ssh -i ~/.ssh/pubg-oracle-azure azureuser@158.158.53.29
lsblk
df -h /data /restore
cd ~/pubg-oracle
sudo docker compose -f docker-compose.yml -f compose.azure.yaml ps
```

> "The data disk is mounted at /data by UUID; PostgreSQL, the CSVs and the models live
> there. The four containers are healthy. The database publishes no port."

## 2:45–3:45 — Live HTTPS and closed ports

Open `https://pubg-oracle-az.spaincentral.cloudapp.azure.com/`. Show the padlock and the
certificate issuer (Let's Encrypt), then:

```bash
curl -s https://pubg-oracle-az.spaincentral.cloudapp.azure.com/health
```

From the laptop, on camera:

```powershell
Test-NetConnection pubg-oracle-az.spaincentral.cloudapp.azure.com -Port 5432
Test-NetConnection pubg-oracle-az.spaincentral.cloudapp.azure.com -Port 8000
```

> "5432 and 8000 are closed from the Internet. 443 is open through Caddy."

## 3:45–5:00 — Disk, snapshot, restore

Portal: show `disk-pubg-data`, then the snapshot
`snap-pubg-data-20261205T135716Z` (Succeeded), then `disk-pubg-restore` attached.

In the terminal:

```bash
sudo cat /restore/backups/marker.txt
sudo sha256sum /restore/backups/marker.txt
sudo docker run --rm --network none \
  -v /restore/postgres:/var/lib/postgresql/data \
  -e POSTGRES_PASSWORD=unused postgres:16.16-bookworm \
  psql -U pubg -d pubg_oracle -c 'SELECT * FROM azure_disk_marker;'
```

> "I wrote a marker row and file, snapshotted the disk, dropped the table and deleted the
> file, then created this disk from the snapshot. Both markers are back; the SHA-256 is
> the one from before the snapshot."

## 5:00–6:00 — Blob and SAS

Portal: storage account → container `backups`. Show `test-object.txt`,
`rbac-proof.txt` and the `postgres/*.dump`. Show the account settings: TLS 1.2,
public blob access disabled.

> "The container is private. A read-only SAS returns 200, the same URL without a SAS is
> rejected, a write with the read-only SAS is 403, and the SAS expires after two minutes."

Show `step5/sas.txt` (already captured) or run:

```bash
bash scripts/azure/07-sas-demo.sh
```

## 6:00–7:00 — RBAC and backup

Portal: storage account → Access control (IAM) → role assignments. Show the VM identity
with **Storage Blob Data Contributor**.

On the VM:

```bash
bash /tmp/09-rbac-proof.sh
```

> "The identity can upload a blob without any key. It cannot list the account keys, and
> it cannot read the resource group: both are AuthorizationFailed. That is the least
> privilege I wanted."

Then show the pg_dump transcript or run:

```bash
STG=stpubgoraclebonus7c4e bash scripts/azure_pg_backup.sh
```

## 7:00–7:40 — Cost and deallocate

Show `COST.md` briefly: about $0.054/hour running, about $7.24/month idle.

```bash
az vm deallocate -g rg-pubg-oracle-azure -n vm-pubg-oracle
az vm get-instance-view -g rg-pubg-oracle-azure -n vm-pubg-oracle \
  --query 'instanceView.statuses[?starts_with(code,`PowerState/`)].code' -o tsv
```

> "The VM is deallocated, so compute stops billing; the disks, snapshot and static IP
> stay for the demo. I prepared the cleanup script but will not run it until marking is
> finished."

## 7:40–8:00 — Close

> "Network, live HTTPS, managed disk snapshot and restore, private Blob with SAS, and a
> scoped managed identity — all verified with the transcripts in docs/azure-evidence."

## Checklist after recording

- [ ] Video is 5–8 minutes and shows the live URL and the portal.
- [ ] No key, SAS token, password or full subscription/tenant ID is visible.
- [ ] VM is deallocated at the end (video shows it).
- [ ] Upload to Canvas together with `report.pdf`.

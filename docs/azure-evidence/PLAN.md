# Azure Bonus — Plan

**Project:** pubg-oracle (CSE363)  
**Branch:** azure-bonus  
**Date:** 2026-12-05  
**Subscription:** Azure for Students, `a64c5b16-…-818e` (tenant `…aaed`), state Enabled  
**Resource group:** `rg-pubg-oracle-azure` (Spain Central) — everything in this group

## Constraints found (not assumed)

| Check | Real result |
|---|---|
| Subscription | Only one: **Azure for Students**, `a64c5b16-…-818e`, Enabled |
| Region policy | `sys.regionrestriction` (Allowed resource deployment regions) allows only `denmarkeast`, `italynorth`, `polandcentral`, `switzerlandnorth`, `spaincentral` |
| B-series availability | `az vm list-skus` has **no Standard_B SKUs** in `italynorth`, `switzerlandnorth`, `polandcentral`; it has them in `spaincentral` and `denmarkeast` |
| Quota (Spain Central) | Standard BS 4 vCPU, Basv2 10, Bsv2 10, Bpsv2 10, 6 regional vCPU |
| Providers | Microsoft.Compute/Network/Storage were NotRegistered; registered successfully |

**Region choice: Spain Central (`spaincentral`).** It is the closest allowed region that also offers B-series VMs. Milan (italynorth) is closer to Egypt but the subscription cannot create B-series there.

## Sizing

| Resource | Choice | Why | Price (Retail API, 2026-12-05) |
|---|---|---|---|
| VM | `Standard_B2als_v2` (2 vCPU, 4 GiB), Ubuntu 24.04 LTS | smallest B size with 4 GiB, enough for the Python/ML image build; B2ats_v2 (1 GiB) exists but the AWS run already needed ~820 MiB RAM+swap and the build is heavier | $0.0489/hour |
| OS disk | 30 GiB StandardSSD_LRS (E4 tier) | smallest practical OS disk; image + Docker layers | $2.40/month |
| Data disk | 4 GiB StandardSSD_LRS (E1) | smallest data disk; PostgreSQL data + models | $0.30/month |
| Snapshot | Standard_LRS, 4 GiB | recovery demo | $0.145/GiB-month ≈ $0.58/month |
| Restored disk | 4 GiB StandardSSD_LRS (E1) | recovery demo, mounted /restore | $0.30/month |
| Public IP | Standard, static, DNS label `pubg-oracle-az` | stable FQDN for Caddy/Let's Encrypt across deallocate | $0.005/hour ≈ $3.65/month |
| Storage | StorageV2 / Standard_LRS, container `backups` | pg_dump + test object + SAS | Hot LRS $0.0184/GiB-month + operations |

**Running cost** ≈ $0.054/hour (VM + public IP, disks are monthly).  
**Idle cost after `az vm deallocate`** ≈ **$7.2/month** (OS disk 2.40 + data disk 0.30 + restored disk 0.30 + snapshot 0.58 + static IP 3.65 + a few cents of blob).

## Network

| Item | Value |
|---|---|
| VNet | `vnet-pubg` 10.20.0.0/16 |
| Public subnet | `snet-public` 10.20.1.0/24 — VM, public IP |
| Private subnet | `snet-private` 10.20.2.0/24 — reserved, no public IP, NSG denies Internet |
| nsg-public | 80, 443 Internet; 22 from current admin IP /32; explicit deny 4000; default 65500 deny |
| nsg-private | 5432 from 10.20.1.0/24 only; deny Internet; default deny |

DB stays in the public-subnet VM container (as on AWS) to avoid a second VM cost; `snet-private` is a real, tested isolation boundary (no public IP, deny rule), documented honestly.

## App deployment

Docker Compose stack `db + api + mcp + caddy`; `bot` and `scheduler` disabled by profiles because Telegram/LLM keys stay empty. Caddy gets a Let's Encrypt certificate for `pubg-oracle-az.spaincentral.cloudapp.azure.com` (cloudapp.azure.com is on the Public Suffix List). Only 80/443 published; 5432/8000/8001 never published. App data on the managed disk: `/data/postgres`, `/data/models`, `/data/data`, `/data/sessions`, `/data/backups`.

## Order of work

1. Resource group, VNet, subnets, NSGs, tag everything → `step2`
2. VM (SSH key, DNS label), Docker, deploy, HTTPS, external checks → `step3`
3. Managed disk, mount `/data`, marker row, snapshot, restore, compare → `step4`
4. Storage account, container, upload/download, SAS works/fails/expires → `step5`
5. Managed identity + Storage Blob Data Contributor at container scope + denied action → `step6`
6. AWS vs Azure comparison, report, diagram, video script, deallocate → final

## Cost control rules

- VM is deallocated between sessions; disks/snapshot/IP kept for the demo.
- No Bastion, NAT Gateway, Load Balancer or second VM.
- `cleanup-azure.sh` is prepared but **not run** until the user confirms marking is finished.

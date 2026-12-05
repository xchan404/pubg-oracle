# AWS vs Azure — the same application on both clouds

The application is identical (Docker Compose: `db`, `api`, `mcp`, `caddy`). Only the
cloud layer differs. AWS facts come from `docs/aws-evidence/README.md`; Azure facts
come from the resources created for this bonus and recorded in `inventory.txt`.

## Side by side

| Concern | AWS (current deployment) | Azure (this bonus) |
|---|---|---|
| Region | `us-east-1` | `spaincentral` (Spain Central) |
| Compute | EC2 `t3.micro` — 2 burstable vCPU, 1 GiB RAM | VM `Standard_B2als_v2` — 2 vCPU, 4 GiB RAM |
| Image | Amazon Linux 2023 | Ubuntu 24.04 LTS (`Ubuntu2404` alias → `ubuntu-24_04-lts`) |
| Network container | VPC `vpc-07bd230c…` 10.0.0.0/16 | VNet `vnet-pubg` 10.20.0.0/16 |
| Public subnet | `subnet-0e742c01…` 10.0.1.0/24 | `snet-public` 10.20.1.0/24 |
| Private subnet | `subnet-02a53e2a…` 10.0.2.0/24, no Internet route | `snet-private` 10.20.2.0/24, NSG denies Internet |
| Internet path | Internet Gateway + public route table; private table has no IGW route | No IGW/NAT object: a Standard public IP on the VM NIC gives inbound/outbound; private subnet is isolated by NSG |
| Firewall | Security group `sg-0a3c5554…`: 80/443 public, 22 from one /32, no 5432/8000/8001 | NSG `nsg-public`: 80/443 Internet, 22 from `196.155.70.181/32`, explicit deny 4000; `nsg-private`: 5432 only from 10.20.1.0/24, deny Internet |
| Public address | Auto-assigned public IPv4, **changes on stop/start** | Standard **static** public IP + DNS label `pubg-oracle-az.spaincentral.cloudapp.azure.com`, kept across deallocate |
| SSH access | Key pair, 22 restricted to one /32 | `ed25519` key, 22 restricted to the admin /32 (port 22 key-only; password auth off) |
| Database exposure | `db` has no `ports:`; no SG rule for 5432 | `db` has no `ports:`; NSG has no Internet rule for 5432; external 5432 closed |
| Block storage | EBS `vol-0737954…` 10 GiB gp3 at `/mnt/pubg-data` | Managed disk `disk-pubg-data` 4 GiB StandardSSD_LRS at `/data` (UUID mount, `nofail`) |
| OS disk | Part of the EC2 root volume | `osdisk-vm-pubg-oracle` 30 GiB StandardSSD_LRS |
| Snapshot | EBS snapshot of the volume | Snapshot `snap-pubg-data-20261205T135716Z` (Standard_LRS, 4 GiB) |
| Restore | New EBS volume from the snapshot, attach, mount | New managed disk `disk-pubg-restore` from the snapshot, LUN 1, mounted at `/restore` |
| Object storage | S3 bucket `pubg-oracle-cse363-…`, versioning ON, Block Public Access ON | StorageV2 `stpubgoraclebonus7c4e`, Standard_LRS, Hot, TLS 1.2, public blob access **off**, private container `backups` |
| Temporary access | S3 presigned URL | Blob **SAS**: read-only, expiry-bound, HTTPS-only |
| Identity for backups | IAM credentials on the instance (`aws s3 cp`) | VM **system-assigned managed identity** + **Storage Blob Data Contributor**, `az login --identity`, no keys on disk |
| HTTPS certificate | Caddy + Let's Encrypt, DuckDNS name | Caddy + Let's Encrypt, `*.spaincentral.cloudapp.azure.com` DNS label (on the Public Suffix List, so a normal certificate is issued) |
| CLI / automation | `aws` CLI, scripts under `scripts/` | `az` CLI 2.94.0, scripts under `scripts/azure/` |
| Infrastructure unit | VPC, subnets, SG, EC2, EBS, S3 created one by one | One resource group `rg-pubg-oracle-azure` contains all 11 resources |

## Differences that mattered in practice

1. **Region availability is not uniform.** The student subscription's policy allowed five
   regions, but `az vm list-skus` showed **no B-series in `italynorth`, `switzerlandnorth`
   or `polandcentral`**. Only `spaincentral` and `denmarkeast` offered them, so Spain
   Central was chosen: the closest allowed region that can actually run the cheapest
   family. AWS did not impose this constraint on `t3.micro`.
2. **Azure splits control-plane and data-plane permissions.** Subscription **Owner** could
   not upload a blob (`--auth-mode login` was denied); `Owner` does not include
   `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/*`. S3 access through
   the IAM identity was a single permission set. The Azure fix is explicit: assign
   **Storage Blob Data Contributor** to the VM identity. The same separation produced a
   useful least-privilege test — the identity can write blobs but cannot list account
   keys or read the resource group.
3. **Static address cost and behaviour.** AWS auto-assigns a public IPv4 that changes on
   stop/start, which is why the AWS session used DuckDNS. Azure keeps a Standard static
   IP and its DNS label across `deallocate`, so the Caddy certificate and DNS name are
   stable — at $0.005/hour ($3.65/month) even while the VM is off.
4. **Stop is not deallocate.** `az vm stop` keeps the VM allocated and billed;
   `az vm deallocate` releases the compute. The scripts use `deallocate`, and the static
   IP, disks, snapshot and storage account remain (about $7.24/month).
5. **Private subnet without NAT.** AWS's private subnet simply has no route to the IGW.
   Azure has no implicit egress for a subnet without a public IP, so `snet-private` is
   isolated by its NSG and has no NAT Gateway (cost avoidance); nothing is deployed in it
   yet, and that is stated honestly rather than pretending it hosts the database.
6. **Billing granularity.** Both bill compute per second/minute, but Azure bills managed
   disks, snapshots and static IPs as separate monthly/hourly meters even when the VM is
   off; AWS EBS and snapshots are also independent, but the public IPv4 is released on
   stop. This changes the idle-cost picture and is reflected in `COST.md`.

## What is the same

Both clouds run the same containers, the same Caddy TLS termination, the same
PostgreSQL-not-published rule, the same 80/443-only ingress, the same tag convention,
and the same recovery idea: snapshot the data volume, destroy the data, restore the
snapshot to a new volume, compare a marker by SHA-256.

## Six-axis analysis (the six required axes, each with our own observation)

### 1. Compute / virtualization
- AWS: EC2 `t3.micro`, 1 GiB RAM, Amazon Linux 2023, `us-east-1`, 2 burstable vCPU.
- Azure: VM `Standard_B2als_v2`, 2 vCPU, 4 GiB, Ubuntu 24.04 LTS, Spain Central;
  the 1-GiB AWS box had to carry the same containers, which is why we chose 4 GiB.
- Observed constraint, not just the choice: the student policy allows only five regions
  and only `spaincentral` + `denmarkeast` have B-series; `az vm list-skus` returned **no
  B-series** in `italynorth`, `switzerlandnorth`, `polandcentral`. Region was forced.
- Size choice evidence: 2 GB swap added on the VM; image built in place; `step3/deploy.txt`.

### 2. Networking / security
- AWS: VPC `10.0.0.0/16`, public + private subnets, security group (one /32 for 22,
  80/443 public, no 5432), Internet Gateway + route tables, no IGW route on private.
- Azure: VNet `vnet-pubg` `10.20.0.0/16`, `snet-public` `10.20.1.0/24`,
  `snet-private` `10.20.2.0/24`, **NSG on each subnet**; NSG is **stateful**;
  inbound **priorities**; explicit `deny-all-inbound` 4000; 80/443 Internet; 22 from
  `<admin-ip>/32`; no NAT; `snet-private` isolated and intentionally empty.
- VNet vs VPC: VNet attaches NSG at subnet or NIC; AWS SG attaches to the ENI and there
  is no network ACL added here; Azure needs no Internet Gateway object; a Standard
  public IP on the NIC gives inbound/outbound. See `inventory.txt`.
- Same proof on both: `db` no `ports:`, 5432 not published, 8000/8001 closed externally;
  Azure result `Test-NetConnection` closed + `nsg` rules; `step3/https-checks.txt`.

### 3. Storage
- AWS: EBS `gp3` 10 GiB data volume at `/mnt/pubg-data` + EBS snapshot + new volume;
  S3 bucket versioning ON, Block Public Access ON, presigned URL.
- Azure: managed disk `disk-pubg-data` 4 GiB StandardSSD_LRS at `/data` + snapshot +
  `disk-pubg-restore` LUN 1 at `/restore`; StorageV2 Standard_LRS Hot **private** Blob,
  TLS 1.2, public blob access **off**, read-only expiring **SAS**; byte-identical;
  200 with SAS / 409 without / 403 write / 403 expired; `step4`, `step5`.
- Recovery demo in both: write marker, snapshot, destroy marker, restore, compare
  SHA-256 `bdb19517…e9fb6`; `step4/snapshot-restore.txt`, `step4/post-loss-state.txt`.
- Observed difference: a disk restored from a snapshot is a block copy with the **same
  ext4 UUID**, so it is mounted by stable LUN path, not UUID; `step4/restore-fstab.txt`.

### 4. IAM
- AWS: IAM credentials on the instance for `aws s3 cp`; access is a policy on the role.
- Azure: **system-assigned managed identity** + exactly one role **Storage Blob Data
  Contributor**; no keys on disk; `az login --identity`.
- Observed data-plane separation: subscription **Owner** cannot upload a blob
  (`--auth-mode login` denied); explicit `AuthorizationFailed` on `listKeys` and on
  reading the resource group; role granted at **storage-account scope**.
- Observed API quirk: **container scope** role assignment returned `MissingSubscription`,
  recorded and then assigned at account scope; `step6/rbac.txt`, `step6/rbac-proof.txt`.

### 5. Pricing / resource management
- AWS baseline: per-second compute + EBS + snapshot meters; public IPv4 released on
  stop; auto-IP changes require DuckDNS.
- Azure observed: B2als_v2 $0.0489/h; disks + snapshot + **static IP keep billing when
  deallocated**; **`az vm stop` still billed vs `az vm deallocate`**; static IP +
  DNS label stable across deallocate; one **resource group** holds all 11 resources;
  all tagged `project=cse363-bonus owner=student`; `az group delete` one-shot cleanup
  (`scripts/azure/cleanup-azure.sh`, **not run**).
- Numbers: ~**$42.94/month running** vs ~**$7.24/month deallocated**; ~$0.0539/hour;
  retail prices saved `step1/retail-prices-2026-12-05.json`; `COST.md`. Compare with
  the AWS baseline already documented, not a claim Azure is cheaper.

### 6. Ease of deployment / administration
- AWS: auto-assigned public IP that changes on restart + DuckDNS; existing S3 + IAM;
  manual piece-by-piece creation.
- Azure: Azure CLI `az` 2.94.0 + idempotent reproducible `scripts/azure/01..10`;
  one resource group; **register providers** (`az provider register`); check
  **region + SKU + quota** before sizing; stable DNS label; `restart:unless-stopped`
  auto-restarts containers; `/data` + `/restore` mount by `nofail`; `az login --identity`.
- Honest cost of learning observed in our run, not hidden: provider registration was
  `NotRegistered`; three allowed regions had no B-series; container-scope RBAC failed
  with `MissingSubscription`; `az vm stop` is not `az vm deallocate`. These are exactly
  the administration facts the bonus asks to expose, and each is in `docs/azure-evidence/`.
- Same app, same Compose, same Caddy TLS, same `db`-not-published rule on both clouds.

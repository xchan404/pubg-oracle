# Portal screenshots to capture

The report is backed by command transcripts, which are stronger evidence than screenshots.
The course also expects Azure Portal screenshots. Capture these twelve; keep the
subscription ID cropped or blurred, and do not open the **Access keys** blade on camera.

Save them in `docs/azure-evidence/screenshots/portal/` with the names below, in order,
window size at least 1920x1080. Capture order follows `VIDEO-SCRIPT.md`. **Mask or
crop** subscription ID, tenant ID, and any SAS token/key; never open the **Access keys**
blade. Add a `docs/azure-evidence/screenshots/portal/INDEX.md`:
`filename | what it shows | verified yes/no`. Any screen that can't be captured or
verified is listed as **missing**, never faked.

| # | Portal page | Show this | Suggested name |
|---|---|---|---|
| 1 | Resource groups → `rg-pubg-oracle-azure` → Overview | Location Spain Central, tags `project=cse363-bonus`, `owner=student`, 11 resources | `01-resource-group.png` |
| 2 | Virtual networks → `vnet-pubg` → Subnets | 10.20.0.0/16, `snet-public` 10.20.1.0/24, `snet-private` 10.20.2.0/24 | `02-vnet-subnets.png` |
| 3 | `nsg-public` → Inbound security rules | 80 and 443 from Internet, 22 from your /32, deny 4000 | `03-nsg-public.png` |
| 4 | `nsg-private` → Inbound security rules | 5432 from 10.20.1.0/24 only, deny Internet | `04-nsg-private.png` |
| 5 | `vm-pubg-oracle` → Overview | Running, `Standard_B2als_v2`, public IP and DNS name, system-assigned identity | `05-vm-overview.png` |
| 6 | `vm-pubg-oracle` → Disks | OS disk, `disk-pubg-data` LUN 0, `disk-pubg-restore` LUN 1 | `06-vm-disks.png` |
| 7 | Disks → `disk-pubg-data` → Snapshots / Snapshots list | `snap-pubg-data-20261205T135716Z`, Succeeded, 4 GiB | `07-snapshot.png` |
| 8 | Storage accounts → `stpubgoraclebonus7c4e` → Configuration | TLS 1.2, public blob access disabled, HTTPS only | `08-storage-config.png` |
| 9 | Storage → Containers → `backups` | `test-object.txt`, `rbac-proof.txt`, `postgres/pubg_oracle_…dump` | `09-container-blobs.png` |
| 10 | Storage → Access control (IAM) → Role assignments | VM identity with **Storage Blob Data Contributor** | `10-iam-role.png` |
| 11 | `vm-pubg-oracle` → Identity | System-assigned = On, object (principal) ID | `11-vm-identity.png` |
| 12 | `vm-pubg-oracle` → Overview after the video | Power state **Deallocated** | `12-deallocated.png` |

Optional if the course asks for cost proof: **Cost Management → Cost analysis** for the
resource group, last 30 days.

## What not to capture

- **Access keys** or **SAS token** blades showing a full secret.
- The subscription or tenant ID in full; crop the header or blur it.
- The `.env` file on the VM, SSH private key material, or the terminal scrollback of the
  deploy (it contains no secrets, but the rule is simpler: do not show it).

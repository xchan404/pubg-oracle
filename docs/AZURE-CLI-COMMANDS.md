# Azure CLI commands used

Every `az` command used to build and verify this deployment, grouped by service, with
the purpose of each. Azure CLI **2.94.0**. Placeholders: `<RG>=rg-pubg-oracle-azure`,
`<STG>=stpubgoraclebonus7c4e`, `<VM>=vm-pubg-oracle`, `<ADMIN_IP>`, `<PRINCIPAL>`,
`<SNAP>`, `<DISK>`, `<SUB_ID>`. Subscription/tenant IDs are masked; no keys or SAS
tokens are shown. Full working versions live in `scripts/azure/`.

Requirement check: **at least 3 Azure CLI operations across at least 2 services** — this
uses many operations across `account`, `provider`, `policy`, `group`, `network`,
`vm`, `disk`, `snapshot`, `storage`, `role`, `ad`. Nothing below is invented; flags
match `az <cmd> --help` and what `scripts/azure/` actually runs.

## Session / identity

| Command | Purpose |
|---|---|
| `az login` | Sign in interactively (run by Mohamed; **not** run by the agent). |
| `az login --identity` | On the VM, authenticate as the **system-assigned managed identity** (no keys). `09-rbac-proof.sh`, `scripts/azure_pg_backup.sh`. |
| `az account show` | Show current subscription/tenant/user and state. |
| `az account list --output table` | List subscriptions to pick `Azure for Students`. |
| `az ad signed-in-user show --query id -o tsv` | Get the signed-in user's object id (for `role assignment list`). `05-rbac.sh`. |
| `az version` | Confirm CLI version. `10-inventory.sh`. |

## Provider / policy discovery

| Command | Purpose |
|---|---|
| `az provider list --query "[?registrationState=='NotRegistered'].namespace"` | Find providers that must be registered. |
| `az provider register --namespace Microsoft.Compute` | Register a provider (also `Microsoft.Network`, `Microsoft.Storage`). |
| `az provider show -n Microsoft.Compute --query registrationState` | Confirm `Registered`. |
| `az policy assignment list` | Inspect policy assignments; read the `sys.regionrestriction` allowed-region policy. `step1`. |

## Size / quota discovery

| Command | Purpose |
|---|---|
| `az vm list-skus -l spaincentral --resource-type virtualMachines --query "[?starts_with(name,'Standard_B')]"` | Find the cheapest allowed **B-series** size; confirm it exists in the region. `02-vm.sh` comment, `PLAN.md`. |
| `az vm list-skus -l <region> ...` | Repeat per region; three of the five allowed regions had no B-series. |
| `az vm usage list -l spaincentral -o table` | Check vCPU / disk quota before creating. `PLAN.md`. |

## Resource group

| Command | Purpose |
|---|---|
| `az group create -n <RG> -l spaincentral --tags project=cse363-bonus owner=student` | Create the single tagged resource group. `01-network.sh`. |
| `az group show -n <RG>` | Show location, tags, provisioning state; also the **denied** RBAC test (`AuthorizationFailed`). `10-inventory.sh`, `09-rbac-proof.sh`. |
| `az resource list -g <RG> -o table` | List every resource in the group (11). `10-inventory.sh`. |
| `az group delete -n <RG> --yes --no-wait` | **Irreversible** teardown. In `cleanup-azure.sh`; **NOT run**. |

## Network (VNet / NSG / public IP)

| Command | Purpose |
|---|---|
| `az network vnet create -g <RG> -n vnet-pubg -l spaincentral --address-prefix 10.20.0.0/16 --tags ...` | Create the VNet. |
| `az network vnet subnet create -g <RG> --vnet-name vnet-pubg -n snet-public --address-prefix 10.20.1.0/24` | Create the public subnet. |
| `az network vnet subnet create ... -n snet-private --address-prefix 10.20.2.0/24` | Create the private subnet. |
| `az network vnet subnet update ... --network-security-group <nsg>` | Attach an NSG to a subnet. (Azure subnets cannot be tagged; `01-network.sh`.) |
| `az network vnet show -n vnet-pubg` / `az network vnet subnet list --vnet-name vnet-pubg` | Verify VNet + subnets. |
| `az network nsg create -g <RG> -n nsg-public` / `nsg-private` | Create NSGs (tagged). |
| `az network nsg rule create --nsg-name nsg-public -n allow-http --priority 100 --direction Inbound --access Allow --protocol Tcp --source-address-prefixes Internet --destination-port-ranges 80` | Open TCP 80 publicly. |
| `az network nsg rule create --nsg-name nsg-public -n allow-https --priority 110 ... --destination-port-ranges 443` | Open TCP 443 publicly. |
| `az network nsg rule create --nsg-name nsg-public -n allow-ssh-admin-ip --priority 120 ... --source-address-prefixes <ADMIN_IP>/32 --destination-port-ranges 22` | **Key-only SSH restricted to one admin IP /32**. |
| `az network nsg rule create --nsg-name nsg-public -n deny-all-inbound --priority 4000 --access Deny --protocol '*' --destination-port-ranges '*'` | Explicit deny everything else inbound. |
| `az network nsg rule create --nsg-name nsg-private -n allow-postgres-from-public-subnet --priority 100 ... --source-address-prefixes 10.20.1.0/24 --destination-port-ranges 5432` | Allow DB only from the public subnet. |
| `az network nsg rule create --nsg-name nsg-private -n deny-internet-inbound --priority 200 --access Deny --source-address-prefixes Internet` | Deny Internet on the private subnet. |
| `az network nsg rule list -n <nsg>` | Verify rules. `step2`, `inventory.txt`. |
| `az network public-ip show -n pip-pubg-oracle --query ipAddress -o tsv` | Read the assigned public IPv4. `03-disk.sh`, `08-snapshot-demo.sh`. |
| `az network public-ip show -n pip-pubg-oracle --query dnsSettings.fqdn -o tsv` | Read the FQDN `pubg-oracle-az.spaincentral.cloudapp.azure.com`. `02-vm.sh`. |

## VM

| Command | Purpose |
|---|---|
| `az vm create -g <RG> -n <VM> -l spaincentral --image Ubuntu2404 --size Standard_B2als_v2 --admin-username azureuser --ssh-key-values <pubkey> --public-ip-address pip-pubg-oracle --public-ip-sku Standard ...` | Create Ubuntu VM, **SSH key only**, static IP. `02-vm.sh`. |
| `az vm list-ip-addresses -g <RG> -n <VM>` | Show public/private IPs. |
| `az vm show -n <VM> --query identity.principalId -o tsv` | Get the managed-identity principal id. `05-rbac.sh`. |
| `az vm identity assign -g <RG> -n <VM>` | Assign a **system-assigned managed identity**. `05-rbac.sh`. |
| `az vm start -g <RG> -n <VM>` | Start the VM (real command; run by Mohamed here). |
| `az vm deallocate -g <RG> -n <VM>` | **Deallocate** to stop compute billing (not `az vm stop`). `COST.md`. |
| `az vm stop -g <RG> -n <VM>` | Stop the OS but **still billed**; not used. Documented contrast. |
| `az vm get-instance-view -n <VM> --query instanceView.statuses[?starts_with(code,\`PowerState/\`)].code -o tsv` | Confirm `PowerState/running` / `PowerState/deallocated`. |
| `az vm disk attach -g <RG> --vm-name <VM> -n <DISK> --lun 0` / `--lun 1` | Attach data disk (LUN 0) / restored disk (LUN 1). `03-disk.sh`, `08-snapshot-demo.sh`. |

## Managed disks / snapshots

| Command | Purpose |
|---|---|
| `az disk create -g <RG> -n disk-pubg-data --size-gb 4 --sku StandardSSD_LRS --tags ...` | Create the 4 GiB data disk. `03-disk.sh`. |
| `az disk create -g <RG> -n disk-pubg-restore --source <SNAP> --tags ...` | Create a new disk **from a snapshot**. |
| `az disk show -n <DISK> --query id -o tsv` | Get disk resource id. `08-snapshot-demo.sh`. |
| `az disk list -g <RG>` | List disks. |
| `az snapshot create -g <RG> -n <SNAP> --source <DISK_ID> --sku Standard_LRS` | Take a snapshot (DB stopped first for consistency). `08-snapshot-demo.sh`. |
| `az snapshot list -g <RG>` / `az snapshot show -n <SNAP>` | Verify snapshot `Succeeded`. |

## Storage / Blob / SAS

| Command | Purpose |
|---|---|
| `az storage account create -g <RG> -n <STG> -l spaincentral --sku Standard_LRS --kind StorageV2 --min-tls-version TLS1_2 --https-only true --allow-blob-public-access false --tags ...` | Create private TLS1.2 storage. `04-storage.sh`. |
| `az storage account show -n <STG> --query id -o tsv` | Get account id for the RBAC scope. `05-rbac.sh`. |
| `az storage account keys list ...` | **Denied** for the VM identity (`AuthorizationFailed`, no `listKeys`); proof of least privilege. `09-rbac-proof.sh`. |
| `az storage container create -n backups --account-name <STG> --auth-mode login` | Create a private container (public access disabled at account level). `04-storage.sh`. |
| `az storage container show -n backups --account-name <STG>` | Verify container. |
| `az storage blob upload -c backups -n <name> -f <file> --account-name <STG> [--auth-mode key\|login] [--overwrite]` | Upload a blob. `06`, `09`, `azure_pg_backup.sh`. |
| `az storage blob download -c backups -n <name> -f <file> --account-name <STG>` | Download a blob; compare SHA-256. `06`. |
| `az storage blob show -c backups -n <name> --account-name <STG>` | Show blob properties. |
| `az storage blob list -c backups --account-name <STG> [--auth-mode login]` | List blobs. |
| `az storage blob generate-sas -c backups -n <name> --account-name <STG> --permissions r --expiry <UTC> --https-only --auth-mode key -o tsv` | Create a **read-only, expiring, HTTPS-only SAS**; printed **masked** (`sig****`), never in full. `07-sas-demo.sh`, `step5/sas.txt`. |

## RBAC

| Command | Purpose |
|---|---|
| `az role assignment create --assignee-object-id <PRINCIPAL> --assignee-principal-type ServicePrincipal --role "Storage Blob Data Contributor" --scope <STG_ID>` | Grant **one least-privilege role** at storage-account scope. `05-rbac.sh`. (Container scope attempt recorded: `MissingSubscription`.) |
| `az role assignment list --assignee <id> --all` | Verify assignments. `05-rbac.sh`, `10-inventory.sh`. |

## Backup

| Command | Purpose |
|---|---|
| `pg_dump -Fc ... \| az storage blob upload ... --auth-mode login` | `scripts/azure_pg_backup.sh`: PostgreSQL custom-format dump to private Blob **via managed identity**, no key. `step6/pg-backup.txt`. |

## Cleanup (not run)

| Command | Purpose |
|---|---|
| `az group delete -n <RG> --yes --no-wait` + `az group exists -n <RG>` | `scripts/azure/cleanup-azure.sh`; **NOT executed**. Deallocating (`az vm deallocate`) is not deletion. |

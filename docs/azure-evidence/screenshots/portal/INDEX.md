# Azure Portal Screenshots Index

All 12 Azure Portal screenshots captured at `1920x1080` from an authenticated portal session (`rg-pubg-oracle-azure`, `Spain Central`) with Subscription ID, Tenant ID, and account email masked, paired with masked plain-text accessibility DOM dumps verified for non-empty content and absence of loading spinners, errors, or sign-in prompts. Storage **Access keys** and unmasked **SAS** blades were never opened.

| File | What it shows | Assertions passed | DOM dump file |
|---|---|---|---|
| [01-resource-group.png](01-resource-group.png) | `rg-pubg-oracle-azure` Overview: `Spain Central`, tags `project=cse363-bonus`, `owner=student`, `Showing 11 of 11` resources | yes | [01-resource-group.txt](01-resource-group.txt) |
| [02-vnet-subnets.png](02-vnet-subnets.png) | `vnet-pubg` Subnets: `snet-public` (`10.20.1.0/24`, `nsg-public`) and `snet-private` (`10.20.2.0/24`, `nsg-private`) | yes | [02-vnet-subnets.txt](02-vnet-subnets.txt) |
| [03-nsg-public.png](03-nsg-public.png) | `nsg-public` Inbound rules: `allow-http` (`80`), `allow-https` (`443`), `allow-ssh-admin-ip` (`22` from `196.155.70.181/32`), `deny-all-inbound` (`4000`) | yes | [03-nsg-public.txt](03-nsg-public.txt) |
| [04-nsg-private.png](04-nsg-private.png) | `nsg-private` Inbound rules: `allow-postgres-from-public-subnet` (`5432` from `10.20.1.0/24` only), `deny-internet-inbound` (`200`) | yes | [04-nsg-private.txt](04-nsg-private.txt) |
| [05-vm-overview.png](05-vm-overview.png) | `vm-pubg-oracle` Overview (Running): `Standard_B2als_v2`, Linux (`ubuntu 24.04`), IP `158.158.53.29`, DNS `pubg-oracle-az.spaincentral.cloudapp.azure.com` | yes | [05-vm-overview.txt](05-vm-overview.txt) |
| [06-vm-disks.png](06-vm-disks.png) | `vm-pubg-oracle` Disks: OS disk `osdisk-vm-pubg-oracle` (`30 GiB`), LUN `0` `disk-pubg-data` (`4 GiB`), LUN `1` `disk-pubg-restore` (`4 GiB`) | yes | [06-vm-disks.txt](06-vm-disks.txt) |
| [07-snapshot.png](07-snapshot.png) | `snap-pubg-data-20261205T135716Z` Overview: `Succeeded`, `100%`, `4 GiB`, source `disk-pubg-data` | yes | [07-snapshot.txt](07-snapshot.txt) |
| [08-storage-config.png](08-storage-config.png) | `stpubgoraclebonus7c4e` Configuration: `Secure transfer required` = `Enabled`, `Allow Blob anonymous access` = `Disabled`, `Minimum TLS version` = `Version 1.2` | yes | [08-storage-config.txt](08-storage-config.txt) |
| [09-container-blobs.png](09-container-blobs.png) | Private container `backups`: `rbac-proof.txt` (`36 B`), `test-object.txt` (`100 B`), `backups/` prefix (`postgres/pubg_oracle_*.dump`) | yes | [09-container-blobs.txt](09-container-blobs.txt) |
| [10-iam-role.png](10-iam-role.png) | `stpubgoraclebonus7c4e` IAM Role assignments: `vm-pubg-oracle` managed identity assigned `Storage Blob Data Contributor` scoped to `This resource` | yes | [10-iam-role.txt](10-iam-role.txt) |
| [11-vm-identity.png](11-vm-identity.png) | `vm-pubg-oracle` Identity: `System assigned` = `On`, Object (principal) ID `8532749d-be68-4086-8a6f-7833ef59d7bc` | yes | [11-vm-identity.txt](11-vm-identity.txt) |
| [12-deallocated.png](12-deallocated.png) | `vm-pubg-oracle` Overview after filmed `az vm deallocate`: `Status` = `Stopped (deallocated)` | yes | [12-deallocated.txt](12-deallocated.txt) |

# Cost and teardown

All prices are pay-as-you-go retail prices for **Spain Central** returned by the Azure
Retail Prices API on **5 December 2026** and saved in
`step1/retail-prices-2026-12-05.json`. Student credit is not modelled; these are the
real meters that consume it.

## Monthly cost

| Meter | Unit price | Quantity | Running 730 h | Deallocated |
|---|---|---|---|---|
| VM `Standard_B2als_v2` (Linux) | $0.0489/h | 730 h | $35.70 | $0.00 |
| OS disk E4, 32 GiB StandardSSD_LRS | $2.40/month | 1 | $2.40 | $2.40 |
| Data disk E1, 4 GiB StandardSSD_LRS | $0.30/month | 1 | $0.30 | $0.30 |
| Restore disk E1, 4 GiB StandardSSD_LRS | $0.30/month | 1 | $0.30 | $0.30 |
| Snapshot, Standard_LRS | $0.145/GiB-month | 4 GiB | $0.58 | $0.58 |
| Static public IP, Standard | $0.005/h | 730 h | $3.65 | $3.65 |
| Blob Hot LRS + operations | $0.0184/GiB-month | ~0.2 GB | ~$0.01 | ~$0.01 |
| **Total** | | | **~$42.94** | **~$7.24** |

**Per lab hour** (VM + static IP only): $0.0489 + $0.005 = **$0.0539/h**.

**$100 student credit:** about **2.3 months** if the VM runs continuously, or about
**13.7 months** if it is deallocated between sessions (idle meters only).

The disk, snapshot and IP meters continue while the VM is deallocated. That is the price
of keeping the evidence and the stable DNS name; it is not an accident.

## Stop vs deallocate

`az vm stop` keeps the VM allocated and **still bills the compute**. Use:

```bash
az vm deallocate -g rg-pubg-oracle-azure -n vm-pubg-oracle
az vm get-instance-view -g rg-pubg-oracle-azure -n vm-pubg-oracle \
  --query 'instanceView.statuses[?starts_with(code,`PowerState/`)].code' -o tsv
# expect: PowerState/deallocated
```

Start again with:

```bash
az vm start -g rg-pubg-oracle-azure -n vm-pubg-oracle
```

The static IP and DNS name
`pubg-oracle-az.spaincentral.cloudapp.azure.com` do not change, so Caddy keeps its
certificate and the URL in this report stays valid.

## Teardown (prepared, deliberately not run)

`scripts/azure/cleanup-azure.sh` deletes the whole resource group. It is **not run**
before marking because the live URL, disks, snapshot and blobs are the evidence.

```bash
# irreversible: deletes the VM, both disks, snapshot, IP, VNet, NSGs, storage account
bash scripts/azure/cleanup-azure.sh
```

It asks for confirmation and then runs:

```bash
az group delete -n rg-pubg-oracle-azure --yes --no-wait
az group exists -n rg-pubg-oracle-azure   # false when done
```

Before deleting, confirm that the course does not need the live URL for moderation. After
deletion the cost stops completely; the report, diagram and transcripts in this folder
remain.

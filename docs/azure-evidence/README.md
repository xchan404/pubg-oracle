# Azure bonus — evidence index

**Project:** pubg-oracle (CSE363) · **Branch:** `azure-bonus` · **Date:** 5 December 2026
**Live:** https://pubg-oracle-az.spaincentral.cloudapp.azure.com
**Resource group:** `rg-pubg-oracle-azure`, Spain Central, tags `project=cse363-bonus owner=student`

## Read in this order

| File | What it is |
|---|---|
| [`report.pdf`](report.pdf) / [`report.html`](report.html) | The 6-page report with the diagram and results |
| [`PLAN.md`](PLAN.md) | Constraints found, region and size decisions, order of work |
| [`COMPARISON.md`](COMPARISON.md) | AWS vs Azure, resource by resource |
| [`COST.md`](COST.md) | Prices, running vs deallocated cost, teardown |
| [`VIDEO-SCRIPT.md`](VIDEO-SCRIPT.md) | 5–8 minute recording plan |
| [`SCREENSHOTS.md`](SCREENSHOTS.md) | The twelve portal screenshots to capture |
| [`inventory.txt`](inventory.txt) | Every resource, size, NSG rule and role assignment |

## Evidence by step

| Step | Folder | Proves |
|---|---|---|
| 1 | `step1/retail-prices-2026-12-05.json` | Raw retail prices used in the report |
| 2 | `step2/network.txt` | Resource group, VNet, subnets, NSGs |
| 3 | `step3/` | VM creation, Docker build, live HTTPS, closed ports, API data |
| 4 | `step4/` | Managed disk, snapshot, simulated loss, restored disk |
| 5 | `step5/` | Blob upload/download, SAS allowed/denied/expired |
| 6 | `step6/` | Managed identity, RBAC allowed/denied, pg_dump to Blob |

## Reproduce

```bash
az login
LOC=spaincentral bash scripts/azure/01-network.sh
LOC=spaincentral SIZE=Standard_B2als_v2 IMAGE=Ubuntu2404 DNS=pubg-oracle-az bash scripts/azure/02-vm.sh
LOC=spaincentral bash scripts/azure/03-disk.sh create
# deploy-app.sh runs on the VM, then:
LOC=spaincentral STG=stpubgoraclebonus7c4e bash scripts/azure/04-storage.sh
STG=stpubgoraclebonus7c4e bash scripts/azure/05-rbac.sh
STG=stpubgoraclebonus7c4e bash scripts/azure/06-storage-demo.sh
STG=stpubgoraclebonus7c4e bash scripts/azure/07-sas-demo.sh
LOC=spaincentral bash scripts/azure/08-snapshot-demo.sh
# 09-rbac-proof.sh runs on the VM:
#   scp scripts/azure/09-rbac-proof.sh azureuser@<ip>:/tmp/
#   ssh azureuser@<ip> 'bash /tmp/09-rbac-proof.sh'
bash scripts/azure/10-inventory.sh
```

The scripts are idempotent where Azure allows it; `08-snapshot-demo.sh` creates a new
timestamped snapshot each run. The only script that deletes anything irreversible is
`cleanup-azure.sh`, and it has **not** been run.

## Status

All Azure items are done and verified with the transcripts above. The video and portal
screenshots are manual and belong to the student. The VM has been deallocated so compute
billing stops (`step3/deallocate.txt`); start it again with
`az vm start -g rg-pubg-oracle-azure -n vm-pubg-oracle` before recording.

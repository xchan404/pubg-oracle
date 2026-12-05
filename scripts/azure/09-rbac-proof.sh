#!/usr/bin/env bash
# 09-rbac-proof.sh - run ON the Azure VM after 05-rbac.sh and install-az-on-vm.sh.
# Proves least privilege with the VM's system-assigned managed identity:
#   1. the identity can write/read the private backups container (allowed role)
#   2. it cannot list the storage account keys (no listKeys action)
#   3. it cannot read the resource group through ARM (no Reader on the RG)
set -euo pipefail

STG="${STG:-stpubgoraclebonus7c4e}"
CONTAINER="${CONTAINER:-backups}"
RG="${RG:-rg-pubg-oracle-azure}"

echo "== identity in use =="
az account show --query '{subscription:name, signedInAs:user.name, state:state}' -o table

echo
echo "== allowed: upload a test object with --auth-mode login (no keys) =="
printf 'rbac-proof utc=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > /tmp/rbac-proof.txt
az storage blob upload --account-name "$STG" -c "$CONTAINER" -n rbac-proof.txt \
  -f /tmp/rbac-proof.txt --auth-mode login --overwrite --only-show-errors
az storage blob show --account-name "$STG" -c "$CONTAINER" -n rbac-proof.txt \
  --auth-mode login --query '{name:name,size:properties.contentLength,lastModified:properties.lastModified}' -o table

echo
echo "== denied: storage account keys (needs Microsoft.Storage/storageAccounts/listKeys/action) =="
if az storage account keys list -g "$RG" -n "$STG" -o none 2>/tmp/deny-keys.txt; then
  echo "UNEXPECTED: the identity listed the account keys"
else
  echo "denied as expected:"
  sed 's/^/  /' /tmp/deny-keys.txt
fi

echo
echo "== denied: reading the resource group over ARM (no Reader on the RG) =="
if az group show -n "$RG" -o none 2>/tmp/deny-rg.txt; then
  echo "UNEXPECTED: the identity read the resource group"
else
  echo "denied as expected:"
  sed 's/^/  /' /tmp/deny-rg.txt
fi

echo
echo "rbac proof complete"

#!/usr/bin/env bash
# 05-rbac.sh - system-assigned managed identity on the VM + least-privilege
# role assignment scoped to the one Blob container. Azure bonus item 4.
#
# Usage:
#   STG=stpubgoraclebonusab12 LOC=... bash scripts/azure/05-rbac.sh
#
# Then, on the VM:
#   az login --identity
#   az storage blob list -c backups --account-name <STG> --auth-mode login
#   az group list            # expected: AuthorizationFailed (outside scope)
set -euo pipefail

RG="${RG:-rg-pubg-oracle-azure}"
VM="${VM:-vm-pubg-oracle}"
STG="${STG:?set STG to the storage account created by 04-storage.sh}"
CONTAINER="${CONTAINER:-backups}"

echo "== identities / roles before =="
az role assignment list --assignee "$(az ad signed-in-user show --query id -o tsv 2>/dev/null || true)" \
  --all --output table 2>/dev/null || echo "(signed-in user lookup not available)"

echo "== assign system-assigned identity to $VM =="
PRINCIPAL=$(az vm identity assign -g "$RG" -n "$VM" --query principalId -o tsv)
echo "principalId: $PRINCIPAL"

SCOPE=$(az storage container show --account-name "$STG" -n "$CONTAINER" \
  --auth-mode login --query id -o tsv)
echo "scope: $SCOPE"

echo "== assign Storage Blob Data Contributor at container scope =="
az role assignment create \
  --assignee-object-id "$PRINCIPAL" \
  --assignee-principal-type ServicePrincipal \
  --role "Storage Blob Data Contributor" \
  --scope "$SCOPE" --output table

echo "== assignments for the VM identity =="
az role assignment list --assignee "$PRINCIPAL" --all \
  --query '[].{role:roleDefinitionName,scope:scope}' --output table

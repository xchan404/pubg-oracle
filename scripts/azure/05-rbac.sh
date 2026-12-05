#!/usr/bin/env bash
# 05-rbac.sh - system-assigned managed identity on the VM + least-privilege
# role assignment for Blob access. Azure bonus item 4.
#
# Usage:
#   STG=stpubgoraclebonus7c4e bash scripts/azure/05-rbac.sh
#
# Then, on the VM:
#   az login --identity
#   az storage blob list -c backups --account-name <STG> --auth-mode login
#   az group show -n rg-pubg-oracle-azure   # expected: AuthorizationFailed (outside scope)
#
# Scope note: container scope is tried first because it is the least privilege.
# On this student subscription the ARM API rejected a container scope with
# MissingSubscription (transcript: step6/rbac.txt), so the script falls back to
# the storage-account scope. That fallback is what the report describes.
set -euo pipefail

RG="${RG:-rg-pubg-oracle-azure}"
VM="${VM:-vm-pubg-oracle}"
STG="${STG:?set STG to the storage account created by 04-storage.sh}"
CONTAINER="${CONTAINER:-backups}"

echo "== identities / roles before =="
USER_ID=$(az ad signed-in-user show --query id -o tsv 2>/dev/null || true)
if [[ -n "$USER_ID" ]]; then
  az role assignment list --assignee "$USER_ID" --all \
    --query '[].{role:roleDefinitionName,scope:scope}' --output table
else
  echo "(signed-in user object id not available; skipping listing)"
fi

echo "== assign system-assigned identity to $VM =="
az vm identity assign -g "$RG" -n "$VM" --output none
PRINCIPAL=$(az vm show -g "$RG" -n "$VM" --query identity.principalId -o tsv)
echo "principalId: $PRINCIPAL"

STG_ID=$(az storage account show -g "$RG" -n "$STG" --query id -o tsv)
CONTAINER_SCOPE="$STG_ID/blobServices/default/containers/$CONTAINER"

echo "== assign Storage Blob Data Contributor =="
echo "trying container scope first (least privilege): $CONTAINER_SCOPE"
if az role assignment create \
    --assignee-object-id "$PRINCIPAL" \
    --assignee-principal-type ServicePrincipal \
    --role "Storage Blob Data Contributor" \
    --scope "$CONTAINER_SCOPE" --output none; then
  echo "assigned at container scope"
else
  echo "container scope rejected by the API; falling back to storage account scope"
  az role assignment create \
    --assignee-object-id "$PRINCIPAL" \
    --assignee-principal-type ServicePrincipal \
    --role "Storage Blob Data Contributor" \
    --scope "$STG_ID" --output none
  echo "assigned at storage account scope: $STG_ID"
fi

echo "== assignments for the VM identity =="
az role assignment list --assignee "$PRINCIPAL" --all \
  --query '[].{role:roleDefinitionName,scope:scope}' --output table

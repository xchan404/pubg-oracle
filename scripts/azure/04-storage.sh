#!/usr/bin/env bash
# 04-storage.sh - Storage Account (StorageV2, Standard_LRS, TLS 1.2, no public
# blob access) and a private container. Azure bonus item 3b.
#
# Usage:
#   LOC=... STG=stpubgoraclebonusab12 bash scripts/azure/04-storage.sh
# If STG is unset a globally unique name is generated (4 random hex chars).
set -euo pipefail

RG="${RG:-rg-pubg-oracle-azure}"
LOC="${LOC:?set LOC}"
STG="${STG:-stpubgoraclebonus$(openssl rand -hex 2)}"
CONTAINER="${CONTAINER:-backups}"
TAGS=(project=cse363-bonus owner=student)

echo "storage account: $STG"
az storage account create -g "$RG" -n "$STG" -l "$LOC" \
  --sku Standard_LRS --kind StorageV2 \
  --min-tls-version TLS1_2 --https-only true \
  --allow-blob-public-access false \
  --tags "${TAGS[@]}" --output table

echo "== create private container =="
# The signed-in user is Owner on the student subscription, so login auth works.
az storage container create --account-name "$STG" -n "$CONTAINER" \
  --auth-mode login --output table

az storage container show --account-name "$STG" -n "$CONTAINER" \
  --auth-mode login --query '{name:name,publicAccess:properties.publicAccess}' -o table
echo "STG=$STG"

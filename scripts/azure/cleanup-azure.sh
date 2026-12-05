#!/usr/bin/env bash
# cleanup-azure.sh - delete the whole Azure bonus resource group.
# DO NOT RUN until the user confirms that marking and the demo are finished.
#
# This is the only destructive command in the Azure work and it is scoped to
# one resource group. It never touches AWS or any other Azure resource group.
set -euo pipefail

RG="${RG:-rg-pubg-oracle-azure}"

echo "This will DELETE resource group: $RG"
az resource list -g "$RG" --output table
read -r -p "Type the resource group name to confirm: " CONFIRM
if [[ "$CONFIRM" != "$RG" ]]; then
  echo "aborted"
  exit 1
fi

az group delete --name "$RG" --yes --no-wait
echo "delete requested (async). Verify with: az group show -n $RG"

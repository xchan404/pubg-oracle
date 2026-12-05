#!/usr/bin/env bash
# 02-vm.sh - Ubuntu Linux VM in snet-public, SSH key only, DNS label.
# Azure bonus item 1. Creates a new ed25519 key pair outside the repo if missing.
#
# Usage:
#   LOC=germanywestcentral SIZE=Standard_B2s DOMAIN=pubg-oracle-az bash scripts/azure/02-vm.sh
#
# The public IP is a Standard static IP with a DNS label, so the name
# <label>.<region>.cloudapp.azure.com survives deallocate/start and Caddy can
# obtain a Let's Encrypt certificate without DuckDNS.
set -euo pipefail

RG="${RG:-rg-pubg-oracle-azure}"
LOC="${LOC:?set LOC}"
VNET="${VNET:-vnet-pubg}"
VM="${VM:-vm-pubg-oracle}"
SIZE="${SIZE:?set SIZE after checking az vm list-skus}"
IMAGE="${IMAGE:-Ubuntu2404}"
PIP="${PIP:-pip-pubg-oracle}"
DNS="${DNS:-pubg-oracle-az}"
KEY="${KEY:-$HOME/.ssh/pubg-oracle-azure}"
TAGS=(project=cse363-bonus owner=student)

if [[ ! -f "$KEY" ]]; then
  mkdir -p "$(dirname "$KEY")"
  ssh-keygen -t ed25519 -f "$KEY" -N "" -C "pubg-oracle-azure-bonus"
  chmod 600 "$KEY"
fi

echo "== creating VM $VM ($SIZE, $IMAGE) =="
az vm create -g "$RG" -n "$VM" -l "$LOC" \
  --image "$IMAGE" --size "$SIZE" \
  --vnet-name "$VNET" --subnet snet-public --nsg nsg-public \
  --public-ip-address "$PIP" --public-ip-address-dns-name "$DNS" \
  --public-ip-sku Standard \
  --os-disk-name "osdisk-$VM" --os-disk-size-gb 30 --storage-sku StandardSSD_LRS \
  --admin-username azureuser --ssh-key-values "$KEY.pub" \
  --tags "${TAGS[@]}" --output json

echo "== addresses =="
az vm list-ip-addresses -g "$RG" -n "$VM" --output table

FQDN=$(az network public-ip show -g "$RG" -n "$PIP" --query dnsSettings.fqdn -o tsv)
IP=$(az network public-ip show -g "$RG" -n "$PIP" --query ipAddress -o tsv)
echo "public IP : $IP"
echo "FQDN      : $FQDN"
echo "SSH       : ssh -i $KEY azureuser@$FQDN"

#!/usr/bin/env bash
# 01-network.sh - resource group, VNet, public/private subnets, NSGs.
# Azure bonus item 2. Nothing is created outside $RG.
#
# Usage:
#   LOC=germanywestcentral bash scripts/azure/01-network.sh
#   MY_IP=203.0.113.10 LOC=... bash scripts/azure/01-network.sh
#
# Azure subnets have no built-in "public/private" flag: snet-public is public
# because the VM there has a public IP and nsg-public allows 80/443; snet-private
# has no public IP and nsg-private denies Internet inbound.
set -euo pipefail

RG="${RG:-rg-pubg-oracle-azure}"
LOC="${LOC:?set LOC to the region allowed by the subscription (see PLAN.md)}"
VNET="${VNET:-vnet-pubg}"
TAGS=(project=cse363-bonus owner=student)

MY_IP="${MY_IP:-$(curl -fsS https://api.ipify.org)}"
if [[ "$MY_IP" == *:* ]]; then SSH_CIDR="$MY_IP/128"; else SSH_CIDR="$MY_IP/32"; fi
echo "Admin source IP: $MY_IP ($SSH_CIDR)"

echo "== resource group =="
az group create --name "$RG" --location "$LOC" --tags "${TAGS[@]}" --output table

echo "== VNet + subnets =="
az network vnet create -g "$RG" -n "$VNET" \
  --address-prefixes 10.20.0.0/16 \
  --subnet-name snet-public --subnet-prefixes 10.20.1.0/24 \
  --tags "${TAGS[@]}" --output table

az network vnet subnet create -g "$RG" --vnet-name "$VNET" -n snet-private \
  --address-prefixes 10.20.2.0/24 --output table

echo "== nsg-public: 80/443 Internet, 22 from $SSH_CIDR only =="
az network nsg create -g "$RG" -n nsg-public --tags "${TAGS[@]}" --output table

az network nsg rule create -g "$RG" --nsg-name nsg-public -n allow-http \
  --priority 100 --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefixes Internet --source-port-ranges '*' \
  --destination-address-prefixes '*' --destination-port-ranges 80 \
  --description "HTTP: ACME challenge and redirect" --output table

az network nsg rule create -g "$RG" --nsg-name nsg-public -n allow-https \
  --priority 110 --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefixes Internet --source-port-ranges '*' \
  --destination-address-prefixes '*' --destination-port-ranges 443 \
  --description "HTTPS: Caddy" --output table

az network nsg rule create -g "$RG" --nsg-name nsg-public -n allow-ssh-admin-ip \
  --priority 120 --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefixes "$SSH_CIDR" --source-port-ranges '*' \
  --destination-address-prefixes '*' --destination-port-ranges 22 \
  --description "SSH only from the current admin IP" --output table

az network nsg rule create -g "$RG" --nsg-name nsg-public -n deny-all-inbound \
  --priority 4000 --direction Inbound --access Deny --protocol '*' \
  --source-address-prefixes '*' --source-port-ranges '*' \
  --destination-address-prefixes '*' --destination-port-ranges '*' \
  --description "Explicit deny after the three allows (default rule 65500 also denies)" --output table

echo "== nsg-private: DB port from snet-public only, no Internet =="
az network nsg create -g "$RG" -n nsg-private --tags "${TAGS[@]}" --output table

az network nsg rule create -g "$RG" --nsg-name nsg-private -n allow-postgres-from-public-subnet \
  --priority 100 --direction Inbound --access Allow --protocol Tcp \
  --source-address-prefixes 10.20.1.0/24 --source-port-ranges '*' \
  --destination-address-prefixes '*' --destination-port-ranges 5432 \
  --description "PostgreSQL only from snet-public" --output table

az network nsg rule create -g "$RG" --nsg-name nsg-private -n deny-internet-inbound \
  --priority 200 --direction Inbound --access Deny --protocol '*' \
  --source-address-prefixes Internet --source-port-ranges '*' \
  --destination-address-prefixes '*' --destination-port-ranges '*' \
  --description "No Internet inbound into the private subnet" --output table

echo "== attach NSGs to subnets =="
az network vnet subnet update -g "$RG" --vnet-name "$VNET" -n snet-public \
  --network-security-group nsg-public --output table
az network vnet subnet update -g "$RG" --vnet-name "$VNET" -n snet-private \
  --network-security-group nsg-private --output table

echo "== tag note =="
# Azure subnets are child resources and do not support tags (the API rejects
# a tags member on Microsoft.Network/virtualNetworks/subnets). The VNet, both
# NSGs and the resource group are tagged; subnets inherit the VNet's RG.


echo "== result =="
az network vnet subnet list -g "$RG" --vnet-name "$VNET" --output table

#!/usr/bin/env bash
# 10-inventory.sh - dump the Azure resources used by the bonus as evidence.
# Runs locally with an authenticated az CLI. Output is plain text for the report.
set -euo pipefail
export MSYS_NO_PATHCONV=1

RG="${RG:-rg-pubg-oracle-azure}"
STG="${STG:-stpubgoraclebonus7c4e}"
VM="${VM:-vm-pubg-oracle}"

echo "# resource inventory $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo
echo "== resource group =="
az group show -n "$RG" --query '{name:name,location:location,tags:tags,state:properties.provisioningState}' -o json
echo
echo "== all resources in the group =="
az resource list -g "$RG" \
  --query 'sort_by([].{name:name,type:type,location:location,sku:sku.name}, &type)' -o table
echo
echo "== VM =="
az vm show -g "$RG" -n "$VM" \
  --query '{name:name,size:hardwareProfile.vmSize,os:storageProfile.osDisk.osType,image:storageProfile.imageReference.offer,identity:identity.type,principalId:identity.principalId,location:location}' -o json
echo
echo "== data disks and snapshot =="
az disk list -g "$RG" \
  --query 'sort_by([].{name:name,sizeGb:diskSizeGb,sku:sku.name,state:diskState,managedBy:managedBy}, &name)' -o table
az snapshot list -g "$RG" \
  --query 'sort_by([].{name:name,sizeGb:diskSizeGb,sku:sku.name,source:creationData.sourceResourceId,state:provisioningState,time:timeCreated}, &time)' -o table
echo
echo "== VNet and subnets =="
az network vnet show -g "$RG" -n vnet-pubg \
  --query '{name:name,space:addressSpace.addressPrefixes,subnets:subnets[].{name:name,prefix:addressPrefix,nsg:networkSecurityGroup.id}}' -o json
echo
echo "== NSG rules (public) =="
az network nsg rule list -g "$RG" --nsg-name nsg-public \
  --query 'sort_by([].{priority:priority,name:name,direction:direction,access:access,protocol:protocol,src:sourceAddressPrefix,dstPort:destinationPortRange}, &priority)' -o table
echo
echo "== NSG rules (private) =="
az network nsg rule list -g "$RG" --nsg-name nsg-private \
  --query 'sort_by([].{priority:priority,name:name,direction:direction,access:access,protocol:protocol,src:sourceAddressPrefix,dstPort:destinationPortRange}, &priority)' -o table
echo
echo "== public IP =="
az network public-ip show -g "$RG" -n pip-pubg-oracle \
  --query '{name:name,sku:sku.name,allocation:publicIPAllocationMethod,address:ipAddress,fqdn:dnsSettings.fqdn}' -o json
echo
echo "== storage account =="
az storage account show -g "$RG" -n "$STG" \
  --query '{name:name,kind:kind,sku:sku.name,tier:accessTier,https:enableHttpsTrafficOnly,minTls:minimumTlsVersion,publicBlob:allowBlobPublicAccess,location:location}' -o json
echo
echo "== role assignment on the storage account =="
SCOPE=$(az storage account show -g "$RG" -n "$STG" --query id -o tsv)
az role assignment list --scope "$SCOPE" \
  --query '[].{principal:principalId,role:roleDefinitionName,scope:scope}' -o table

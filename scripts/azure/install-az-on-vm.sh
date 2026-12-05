#!/usr/bin/env bash
# install-az-on-vm.sh - install Azure CLI on Ubuntu and log in with the VM's
# managed identity. Run ON the VM after 05-rbac.sh assigned the role.
set -euo pipefail

if ! command -v az >/dev/null 2>&1; then
  curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash
fi
az version
az login --identity --output table
az account show --query '{name:name,tenantId:tenantId,user:user.name}' --output table

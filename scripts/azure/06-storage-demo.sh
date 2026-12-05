#!/usr/bin/env bash
# 06-storage-demo.sh - upload a test object, download it, compare sha256.
# Run locally with an authenticated az CLI (Owner on the student subscription).
set -euo pipefail
STG="${STG:-stpubgoraclebonus7c4e}"
CONTAINER="${CONTAINER:-backups}"
BLOB="${BLOB:-test-object.txt}"
FILE="${1:-docs/azure-evidence/step5/test-object.txt}"

echo "\$ date -u"; date -u
echo
echo "## sha256 local"
sha256sum "$FILE"
echo
# Owner on the subscription does not include Blob data actions, so the local
# user uses the account key (retrieved internally, never printed). The VM
# managed identity later uses --auth-mode login to prove the RBAC role.
echo "## upload (--auth-mode key; key not printed)"
az storage blob upload --account-name "$STG" -c "$CONTAINER" -n "$BLOB" \
  -f "$FILE" --auth-mode key --overwrite --only-show-errors
echo
echo "## blob show"
az storage blob show --account-name "$STG" -c "$CONTAINER" -n "$BLOB" \
  --auth-mode key --query '{name:name,size:properties.contentLength,type:properties.contentSettings.contentType}' -o table
echo
echo "## download"
TMP="$(mktemp)"
az storage blob download --account-name "$STG" -c "$CONTAINER" -n "$BLOB" \
  -f "$TMP" --auth-mode key --overwrite --only-show-errors
echo "## sha256 downloaded"
sha256sum "$TMP"
echo
echo "## compare"
if cmp -s "$FILE" "$TMP"; then echo "IDENTICAL"; else echo "DIFFERENT"; fi
rm -f "$TMP"

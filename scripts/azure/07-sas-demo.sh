#!/usr/bin/env bash
# 07-sas-demo.sh - demonstrate a read-only, short-lived SAS.
# Never prints the token: only status codes and a masked URL are written.
#
# Expected: 200 with SAS; 409 without (private container); 403 for a write with r-only SAS;
# 200 before expiry, 403 after a 2-minute SAS expires.
set -euo pipefail
STG="${STG:-stpubgoraclebonus7c4e}"
CONTAINER="${CONTAINER:-backups}"
BLOB="${BLOB:-test-object.txt}"
BASE="https://$STG.blob.core.windows.net/$CONTAINER/$BLOB"

status() { curl -s -o /dev/null -w '%{http_code}' "$@"; }

echo "== read-only SAS, 1 hour =="
SAS=$(az storage blob generate-sas --account-name "$STG" -c "$CONTAINER" -n "$BLOB" \
  --permissions r --expiry "$(date -u -d '+1 hour' '+%Y-%m-%dT%H:%M:%SZ')" \
  --https-only --auth-mode key -o tsv)
echo "GET with SAS      : $(status "$BASE?$SAS")   (expect 200)"
echo "GET without SAS   : $(status "$BASE")   (expect 403, private container)"
echo "PUT with r-only SAS: $(status -X PUT -H 'x-ms-blob-type: BlockBlob' --data 'x' "$BASE?$SAS")   (expect 403)"
echo "SAS (masked)      : ${SAS:0:4}****"

echo
echo "== read-only SAS, expires in 2 minutes =="
SHORT=$(az storage blob generate-sas --account-name "$STG" -c "$CONTAINER" -n "$BLOB" \
  --permissions r --expiry "$(date -u -d '+2 minutes' '+%Y-%m-%dT%H:%M:%SZ')" \
  --https-only --auth-mode key -o tsv)
echo "GET before expiry : $(status "$BASE?$SHORT")   (expect 200)"
echo "waiting 130 s for the token to expire..."
sleep 130
echo "GET after expiry  : $(status "$BASE?$SHORT")   (expect 403)"
echo "SAS (masked)      : ${SHORT:0:4}****"

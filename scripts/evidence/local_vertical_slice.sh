#!/usr/bin/env bash
# Milestone B vertical slice on a local multi-container stack (no AWS needed).
# Starts db + api + mcp from docker-compose.yml + compose.dev.yaml under a separate
# project name, with throwaway secrets in a temporary env file (never printed),
# then: create an alert rule through the authenticated MCP endpoint -> api -> PostgreSQL,
# read it back, and query PostgreSQL directly. Run from the repo root.
set -u
P=pubg-mb-check
TD=$(mktemp -d)
ENVF="$TD/local.env"
TOKEN=$(python -c 'import secrets;print(secrets.token_urlsafe(32))')
HASH=$(python -c 'import hashlib,sys;print(hashlib.sha256(sys.argv[1].encode()).hexdigest())' "$TOKEN")
cat > "$ENVF" <<EOF
POSTGRES_USER=pubg
POSTGRES_DB=pubg_oracle
POSTGRES_PASSWORD=$(python -c 'import secrets;print(secrets.token_hex(16))')
INTERNAL_TOKEN=$(python -c 'import secrets;print(secrets.token_hex(16))')
ADMIN_DASHBOARD_TOKEN=$(python -c 'import secrets;print(secrets.token_hex(16))')
API_ID=1
API_HASH=local
MCP_TOKENS_JSON=[{"token_hash":"$HASH","user_id":"milestone-b","role":"write","label":"local-check"}]
EOF
W=$ENVF; command -v cygpath >/dev/null && W=$(cygpath -w "$ENVF")
C="docker compose -p $P --env-file $W -f docker-compose.yml -f compose.dev.yaml"
MCP=http://127.0.0.1:8001/mcp
call() {  # $1 = JSON-RPC body
  curl -s -m 60 -X POST "$MCP" -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
    -H "Accept: application/json, text/event-stream" -d "$1" | sed -n 's/^data: //p'
}
echo "### $(date -u) git $(git rev-parse --short HEAD)"
echo "### 1. $C up -d --build db api mcp"
$C up -d --build db api mcp 2>&1 | grep -E "Started|Healthy|Running|Error" | tail -6
for s in db api mcp; do
  for i in $(seq 1 60); do st=$(docker inspect -f '{{.State.Health.Status}}' "$P-$s-1" 2>/dev/null); [ "$st" = healthy ] && break; sleep 3; done
done
echo "### 2. docker compose ps"
$C ps --format "table {{.Name}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"
echo "### 3. GET http://127.0.0.1:8000/healthz"
curl -s -m 20 -w "  HTTP %{http_code}\n" http://127.0.0.1:8000/healthz
echo "### 4. POST /mcp without a token (expect 401)"
curl -s -o /dev/null -m 20 -w "HTTP %{http_code}\n" -X POST "$MCP" -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
echo "### 5. CREATE: tools/call set_alert_rule (Bearer token of user milestone-b)"
call '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"set_alert_rule","arguments":{"name":"Milestone B check","item_keyword":"glacier","max_price_egp":7500}}}'
echo
echo "### 6. RETRIEVE: tools/call list_my_alert_rules"
call '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"list_my_alert_rules","arguments":{}}}'
echo
echo "### 7. the row in PostgreSQL (db container, psql)"
$C exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "select id,user_id,name,item_keyword,max_price_egp,enabled from user_alert_rules"' </dev/null
echo "### 8. db publishes no host port"
$C port db 5432 2>&1; echo "(exit=$?)"
echo "### 9. teardown: docker compose down -v"
$C down -v 2>&1 | tail -2
rm -rf "$TD"

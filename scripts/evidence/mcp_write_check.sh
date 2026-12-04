#!/usr/bin/env bash
set -u
cd ~/pubg-oracle
C="docker compose -f docker-compose.yml -f compose.aws.yaml"
H="pubgoracle.duckdns.org"; IP=$(curl -s -m 5 https://checkip.amazonaws.com)
RT=$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))'); WT=$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')
cp -p .env .env.bak-pgverify
RT="$RT" WT="$WT" python3 - <<'PY'
import os,json,hashlib,re
p=".env"; s=open(p).read()
m=re.search(r"^MCP_TOKENS_JSON=(.*)$",s,re.M); raw=m.group(1).strip() if m else ""
q=raw[1:-1] if raw[:1] in "'\"" and raw[-1:]==raw[:1] else raw
recs=json.loads(q) if q else []
h=lambda t: hashlib.sha256(t.encode()).hexdigest()
recs+= [{"token_hash":h(os.environ["RT"]),"user_id":"pg-verify-reader","role":"read","label":"pg-verify-temp"},
        {"token_hash":h(os.environ["WT"]),"user_id":"pg-verify-writer","role":"write","label":"pg-verify-temp"}]
line="MCP_TOKENS_JSON='"+json.dumps(recs,separators=(",",":"))+"'"
s=re.sub(r"^MCP_TOKENS_JSON=.*$",lambda _:line,s,flags=re.M) if m else s+"\n"+line+"\n"
open(p,"w").write(s)
print("temporary tokens added:", len(recs), "records total")
PY
$C up -d --no-build mcp >/dev/null 2>&1; sleep 25
call() { curl -s -m 30 --resolve $H:443:$IP -X POST https://$H/mcp -H "Authorization: Bearer $1" -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" -d "$2" | grep '^data:' ; }
psqlq() { $C exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "$0"' "$1" </dev/null; }
echo "== read token -> set_alert_rule (expect Forbidden) =="
call "$RT" '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"set_alert_rule","arguments":{"name":"should-fail","max_price_egp":5000}}}'
echo "== Postgres user_alert_rules before write =="; psqlq "select count(*) from user_alert_rules"
echo "== write token -> set_alert_rule =="
call "$WT" '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"set_alert_rule","arguments":{"name":"pg-verify-rule","max_price_egp":7500,"item_keyword":"m416"}}}'
echo "== Postgres row written (queried inside db container) =="
psqlq "select id,user_id,name,max_price_egp,item_keyword,enabled from user_alert_rules where user_id='pg-verify-writer'"
RID=$(psqlq "select id from user_alert_rules where user_id='pg-verify-writer' order by id desc limit 1")
echo "== write token -> delete_alert_rule id=$RID =="
call "$WT" "{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"tools/call\",\"params\":{\"name\":\"delete_alert_rule\",\"arguments\":{\"rule_id\":$RID}}}"
echo "== Postgres user_alert_rules after delete =="; psqlq "select count(*) from user_alert_rules"
mv -f .env.bak-pgverify .env; chmod 600 .env
$C up -d --no-build mcp >/dev/null 2>&1; sleep 25
echo "== temporary tokens revoked; write token now -> HTTP status =="
curl -s -m 20 --resolve $H:443:$IP -o /dev/null -w '%{http_code}\n' -X POST https://$H/mcp -H "Authorization: Bearer $WT" -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
ls -la .env

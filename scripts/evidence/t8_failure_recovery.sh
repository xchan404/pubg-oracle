#!/usr/bin/env bash
# T8 — operational failure: stop the api container, diagnose from the outside and the inside,
# recover, verify. Run on the EC2 instance from the repo root. Causes about one minute of api downtime.
set -u
C="docker compose -f docker-compose.yml -f compose.aws.yaml"
H=pubgoracle.duckdns.org
code() { curl -s -o /dev/null -m 15 -w '%{http_code}' --resolve "$H:443:127.0.0.1" "https://$H$1"; }
echo "### date"; date -u
echo "### 0. baseline: /healthz through Caddy = $(code /healthz)"
echo "### 1. failure injected: docker compose stop api"
$C stop api </dev/null 2>&1
echo "### 2. symptom seen by users: /healthz through Caddy = $(code /healthz)   (/mcp tools/list needs api too)"
echo "### 3. diagnose: docker compose ps"
$C ps --format "table {{.Name}}\t{{.Status}}" </dev/null
echo "### 3b. diagnose: caddy log (last lines mentioning the api upstream)"
$C logs --no-color --since 2m caddy </dev/null 2>&1 | grep -iE "dial|upstream|api:8000" | tail -3 | cut -c1-300
echo "### 3c. diagnose: docker inspect api state"
docker inspect -f 'status={{.State.Status}} exit={{.State.ExitCode}} finished={{.State.FinishedAt}}' pubg-oracle-api-1
echo "### 4. recover: docker compose start api"
$C start api </dev/null 2>&1
for i in $(seq 1 40); do s=$(docker inspect -f '{{.State.Health.Status}}' pubg-oracle-api-1); [ "$s" = healthy ] && break; sleep 3; done
echo "api health=$s after ~$((i*3)) s"
echo "### 5. verify: /healthz through Caddy = $(code /healthz); /health/data = $(code /health/data)"
$C ps --format "table {{.Name}}\t{{.Status}}" </dev/null
date -u

#!/usr/bin/env bash
# R6 measured comparison: idle memory of the api container for two image tags.
# Usage: bash scripts/evidence/r6_idle_memory.sh <tagA> <tagB> [rounds]
# For each round and tag: start the container (SQLite fallback, no external services),
# wait until GET /healthz answers (fail loudly if it never does), stay idle 60 s,
# then take one `docker stats --no-stream` sample. Tags alternate to spread drift.
set -u
A=${1:?tagA}; B=${2:?tagB}; ROUNDS=${3:-3}
for r in $(seq 1 "$ROUNDS"); do
  for tag in "$A" "$B"; do
    n="r6-$tag-$r"
    docker rm -f "$n" >/dev/null 2>&1
    docker run -d --name "$n" -e API_ID=1 -e API_HASH=x -e ADMIN_DASHBOARD_TOKEN=x "pubg-oracle-api:$tag" >/dev/null
    ok=no
    for i in $(seq 1 60); do
      if docker exec "$n" python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/healthz')" >/dev/null 2>&1; then ok=yes; break; fi
      [ "$(docker inspect -f '{{.State.Running}}' "$n")" = true ] || break
      sleep 2
    done
    if [ "$ok" != yes ]; then
      echo "round $r $tag: NOT HEALTHY"; docker logs --tail 5 "$n" 2>&1; docker rm -f "$n" >/dev/null; continue
    fi
    sleep 60
    echo "round $r $(docker stats --no-stream --format '{{.Name}} mem={{.MemUsage}} cpu={{.CPUPerc}}' "$n") user=$(docker exec "$n" id -un)"
    docker rm -f "$n" >/dev/null
  done
done

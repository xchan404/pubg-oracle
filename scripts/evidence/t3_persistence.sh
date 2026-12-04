#!/usr/bin/env bash
cd ~/pubg-oracle
C="docker compose -f docker-compose.yml -f compose.aws.yaml"
q() { $C exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$0"' "$1" </dev/null; }
wait_healthy() { for i in $(seq 1 40); do s=$(docker inspect -f '{{.State.Health.Status}}' "$1" 2>/dev/null); [ "$s" = healthy ] && break; sleep 3; done; echo "$1 health=$s"; }
echo "### date"; date -u
echo "### step 1: save a synthetic record through the app's SQLAlchemy layer (inside api)"
$C exec -T api python -c "
from database.db import SessionLocal
from database.models import UserAlertRule
with SessionLocal() as s:
    r = UserAlertRule(user_id='t3-synthetic', name='persistence-marker', item_keyword='synthetic-test', max_price_egp=1234.5)
    s.add(r); s.commit(); print('saved id', r.id, r.user_id, r.name)
" </dev/null
echo "### step 2: read it back from Postgres"; q "select id,user_id,name,max_price_egp,created_at from user_alert_rules where user_id='t3-synthetic'"
echo "### container ids before recreate"; docker ps --filter name=pubg-oracle-db-1 --filter name=pubg-oracle-api-1 --format '{{.Names}} {{.ID}} {{.CreatedAt}}'
echo "### step 3: docker compose up -d --force-recreate --no-deps db api"
$C up -d --force-recreate --no-deps db api </dev/null 2>&1
wait_healthy pubg-oracle-db-1; wait_healthy pubg-oracle-api-1
echo "### container ids after recreate"; docker ps --filter name=pubg-oracle-db-1 --filter name=pubg-oracle-api-1 --format '{{.Names}} {{.ID}} {{.CreatedAt}}'
echo "### step 4: read the record again through the app (inside the new api container)"
$C exec -T api python -c "
from database.db import SessionLocal
from database.models import UserAlertRule
with SessionLocal() as s:
    r = s.query(UserAlertRule).filter_by(user_id='t3-synthetic').one()
    print('found id', r.id, r.user_id, r.name, r.max_price_egp, r.created_at)
" </dev/null
echo "### data files on EBS"; sudo du -sh /mnt/pubg-data/postgres; sudo ls -ld /mnt/pubg-data/postgres

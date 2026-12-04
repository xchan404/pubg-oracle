#!/usr/bin/env bash
# Host part of the EC2 stop/start persistence check (R4). Read-only. Run from the repo root on EC2
# after `aws ec2 stop-instances` + `aws ec2 start-instances`.
C="docker compose -f docker-compose.yml -f compose.aws.yaml"
wait_healthy() { for i in $(seq 1 60); do s=$(docker inspect -f '{{.State.Health.Status}}' "$1" 2>/dev/null); [ "$s" = healthy ] && break; sleep 5; done; echo "$1 health=$s"; }
echo "### date"; date -u
echo "### uptime (proves a fresh boot)"; uptime
echo "### public IP seen by the instance"; curl -s -m 5 https://checkip.amazonaws.com
echo "### swap after boot"; swapon --show
echo "### EBS mount after boot"; df -h /mnt/pubg-data | tail -1
wait_healthy pubg-oracle-db-1; wait_healthy pubg-oracle-api-1
echo "### docker compose ps"; $C ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}" </dev/null
echo "### read the T3 record through the app (inside api)"
$C exec -T api python -c "
from database.db import SessionLocal
from database.models import UserAlertRule
with SessionLocal() as s:
    r = s.query(UserAlertRule).filter_by(user_id='t3-synthetic').one()
    print('found id', r.id, r.user_id, r.name, r.max_price_egp, r.created_at)
" </dev/null
echo "### free -m"; free -m

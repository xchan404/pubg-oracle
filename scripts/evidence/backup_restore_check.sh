#!/usr/bin/env bash
cd ~/pubg-oracle
C="docker compose -f docker-compose.yml -f compose.aws.yaml"
BK=$(grep '^S3_BUCKET=' .env | cut -d= -f2)
echo "### date"; date -u
echo "### step 1: bash scripts/backup_pg.sh"
bash scripts/backup_pg.sh </dev/null 2>&1 | sed -E 's/[0-9]{12}/<acct>/g'
KEY=$(aws s3 ls "s3://$BK/backups/postgres/" | sort | tail -1 | awk '{print $4}')
echo "### step 2: download the newest dump back from S3: backups/postgres/$KEY"
rm -rf /tmp/pgrestore && mkdir -p /tmp/pgrestore
aws s3 cp "s3://$BK/backups/postgres/$KEY" /tmp/pgrestore/restore.dump --only-show-errors && ls -la /tmp/pgrestore/restore.dump
echo "### step 3: restore into a throwaway Postgres container (no network, deleted afterwards)"
TPW=$(openssl rand -hex 16)
docker run -d --name pg-restore-test --network none -e POSTGRES_PASSWORD="$TPW" -v /tmp/pgrestore:/restore:ro postgres:16.16-bookworm >/dev/null
for i in $(seq 1 30); do docker exec pg-restore-test pg_isready -U postgres >/dev/null 2>&1 && break; sleep 2; done
sleep 3
docker exec pg-restore-test createdb -U postgres restored
docker exec pg-restore-test pg_restore -U postgres -d restored --no-owner /restore/restore.dump && echo "pg_restore exit=0"
echo "### step 4: row counts, live db vs restored copy"
TABLES=$($C exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "select tablename from pg_tables where schemaname=current_schema() order by 1"' </dev/null)
printf '%-18s %8s %9s  %s\n' table live restored status
fail=0
for t in $TABLES; do
  a=$($C exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "select count(*) from \"$0\""' "$t" </dev/null)
  b=$(docker exec pg-restore-test psql -U postgres -d restored -tAc "select count(*) from \"$t\"")
  s=OK; [ "$a" = "$b" ] || { s=MISMATCH; fail=1; }
  printf '%-18s %8s %9s  %s\n' "$t" "$a" "$b" "$s"
done
echo "### step 5: synthetic marker in the restored copy"
docker exec pg-restore-test psql -U postgres -d restored -c "select id,user_id,name,max_price_egp from user_alert_rules where user_id='t3-synthetic'"
docker rm -f pg-restore-test >/dev/null && rm -rf /tmp/pgrestore && echo "throwaway container and temp files removed"
echo "RESULT: $([ $fail = 0 ] && echo PASS || echo FAIL)"

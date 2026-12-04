#!/usr/bin/env bash
cd ~/pubg-oracle
C="docker compose -f docker-compose.yml -f compose.aws.yaml"
q() { $C exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$0"' "$1" </dev/null; }
echo "### date"; date -u
echo "### docker compose ps"; $C ps --format "table {{.Name}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}" </dev/null
echo "### connections per container (pg_stat_activity)"; q "select application_name, state, count(*) from pg_stat_activity where datname=current_database() group by 1,2 order by 1"
echo "### server version"; q "select version()"
echo "### db container mounts"; docker inspect -f '{{range .Mounts}}{{.Type}} {{.Source}} -> {{.Destination}}{{println}}{{end}}' pubg-oracle-db-1
echo "### inside: api -> db:5432 (SQLAlchemy engine used by the app)"
$C exec -T api python -c "from database.db import engine; from sqlalchemy import text; c=engine.connect(); print(engine.dialect.name, engine.url.host, engine.url.port); print(c.execute(text('select current_user, inet_server_port(), now()')).one())" </dev/null
echo "### inside: pg_isready -h db -p 5432"
$C exec -T db pg_isready -h db -p 5432 </dev/null
echo "### docker compose port db 5432"; $C port db 5432 </dev/null; echo "exit=$?"
echo "### docker port pubg-oracle-db-1 (empty = nothing published)"; docker port pubg-oracle-db-1
echo "### ss -ltn on host, filtered for 5432/8000/8001"; sudo ss -ltn | grep -E ':(5432|8000|8001)\b' || echo "no host listener on 5432, 8000 or 8001"
echo "### ss -ltn on host (all TCP listeners)"; sudo ss -ltn
echo "### scheduler logs (last 20)"; $C logs --no-color --tail 20 scheduler </dev/null
echo "### bot state"; docker inspect -f '{{.State.Status}} restarts={{.RestartCount}} exit={{.State.ExitCode}}' pubg-oracle-bot-1
echo "### table write counters (pg_stat_user_tables)"; q "select relname, n_tup_ins, n_tup_upd, n_tup_del, n_live_tup from pg_stat_user_tables order by relname"
echo "### memory"; free -m

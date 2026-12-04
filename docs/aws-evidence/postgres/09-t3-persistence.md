# 09 — T3: record survives recreation of the db and api containers

- **Date:** 2026-12-04 13:00 UTC
- **Run from:** EC2 over SSH
- **Evidence type:** measured (real command output, copied unedited except masking)
- **Result:** PASS — synthetic record id 2 still readable after both containers were recreated

## Commands

```bash
bash scripts/evidence/t3_persistence.sh
```

## Output

```text
### date
Fri Dec  4 13:00:41 UTC 2026
### step 1: save a synthetic record through the app's SQLAlchemy layer (inside api)
saved id 2 t3-synthetic persistence-marker
### step 2: read it back from Postgres
 id |   user_id    |        name        | max_price_egp |         created_at         
----+--------------+--------------------+---------------+----------------------------
  2 | t3-synthetic | persistence-marker |        1234.5 | 2026-12-04 13:00:43.703792
(1 row)

### container ids before recreate
pubg-oracle-api-1 3d5e7aadf440 2026-12-04 12:38:27 +0000 UTC
pubg-oracle-db-1 04e37af176ae 2026-12-04 12:38:02 +0000 UTC
### step 3: docker compose up -d --force-recreate --no-deps db api
 Container pubg-oracle-db-1 Recreate 
 Container pubg-oracle-db-1 Recreated 
 Container pubg-oracle-api-1 Recreate 
 Container pubg-oracle-api-1 Recreated 
 Container pubg-oracle-db-1 Starting 
 Container pubg-oracle-db-1 Started 
 Container pubg-oracle-db-1 Waiting 
 Container pubg-oracle-db-1 Healthy 
 Container pubg-oracle-api-1 Starting 
 Container pubg-oracle-api-1 Started 
pubg-oracle-db-1 health=healthy
pubg-oracle-api-1 health=healthy
### container ids after recreate
pubg-oracle-api-1 e3b669d2bf39 2026-12-04 13:00:44 +0000 UTC
pubg-oracle-db-1 7aabb9e1ffc3 2026-12-04 13:00:44 +0000 UTC
### step 4: read the record again through the app (inside the new api container)
found id 2 t3-synthetic persistence-marker 1234.5 2026-12-04 13:00:43.703792
### data files on EBS
47M	/mnt/pubg-data/postgres
drwx------. 19 systemd-oom systemd-oom 4096 Dec  4 13:00 /mnt/pubg-data/postgres
```

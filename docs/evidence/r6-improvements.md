# R6 — Image/runtime quality improvements and one measured comparison

**Date:** 2026-12-10. **Where measured:** operator laptop, Docker Desktop 29.10.1 (12 CPUs, 7.68 GiB for Docker), not the EC2 instance (its 8 GiB root disk cannot hold a second 2–3 GB image next to the running one). **Evidence type:** measured unless marked otherwise.

## The two improvements

1. **Non-root execution** (already in place before this change, kept): the image runs as `appuser` (uid 1000); `docker image inspect` shows `user=appuser` for both images, and `id -un` inside the running containers prints `appuser`.
2. **Multi-stage build** (new, [`Dockerfile`](../../Dockerfile)): a `builder` stage installs `requirements.txt` into `/opt/venv` and strips bundled test suites and `__pycache__`; the `runtime` stage is a fresh `python:3.12-slim` with only `procps` + `libgomp1`, the virtualenv and the code, copied with `--chown=appuser` (no separate `chown -R` layer). Plus `.dockerignore` now excludes `docs/`, `artifacts/`, `archive/`. Health checks and `restart: unless-stopped` are unchanged in `docker-compose.yml`.

Before = `Dockerfile` at commit `a08f822` (single stage). After = this branch's `Dockerfile`.

## Results

| Metric | Before (single stage) | After (multi-stage) | Change |
|---|---|---|---|
| Image size (`docker images`) | **2.98 GB** (2,978,160,271 bytes) | **2.61 GB** (2,611,796,646 bytes) | **−366 MB (−12.3 %)**, same in every build |
| Clean rebuild time (`time docker build --no-cache`) | 5 m 33.6 s (run 1), 7 m 50.8 s (run 2) | 6 m 55.7 s (run 1, machine busy), 7 m 09.9 s (run 2), 7 m 51.0 s (run 3) | **no measurable change**: run-to-run spread (~2 min, dominated by downloading ~2 GB of wheels) is larger than any difference |
| Idle memory of the api container (`docker stats --no-stream`, 60 s after healthy) | 187.5, 437.8, 260.6, 201.5, 191.4 MiB | 399.0, 216.6, 192.0 MiB | **no measurable change**: same interpreter and libraries; samples overlap |

Notes, in the interest of honesty:
- The run-1 "after" image and the run-2 "after2" image had a bug: `/app` belonged to root, so the container exited at start with `PermissionError: [Errno 13] Permission denied: '/app/logs'`. Their **size** numbers are still valid (the fix changes only directory ownership; run 3 has the same size to within 7,563 bytes), but their memory could not be measured. Run 3 (`after3`) is the fixed Dockerfile and is the one deployed.
- Run 1 "after" overlapped with a pytest run and an S3 upload on the same laptop; run 2 "before2" overlapped with a GitHub release upload. Run 3 ran alone.
- Image size is reported as Docker Desktop shows it; on the EC2 host (different storage driver) the single-stage image showed as **1.99 GB** and the deployed multi-stage image (`ad7df10`) as **1.71 GB** (`docker images`, 2026-12-10) — the same direction (−0.28 GB). Compare sizes only within one machine.

## Exact commands and raw output

```text
8e17c8f feat(infra): add Caddy HTTPS reverse proxy, internal MCP service, and local dev override
### Thu Dec 10 11:22:51 UTC 2026 git rev: a08f822
### time docker build --no-cache -t pubg-oracle-api:before .
sha256:40ad41924768663bf5671240b21d49f542f7f4fa89a0e7d1729fbff53ca82ba8

real	5m33.566s
user	0m0.060s
sys	0m0.061s
### docker images pubg-oracle-api:before
REPOSITORY        TAG       IMAGE ID       SIZE
pubg-oracle-api   before    40ad41924768   2.98GB
bytes=2978160271 user=appuser

### Thu Dec 10 11:29:03 UTC 2026 docker run -d --name mem-before -e API_ID=1 -e API_HASH=x -e ADMIN_DASHBOARD_TOKEN=x pubg-oracle-api:before
3bceb6c90224f62026b150c763d542cfa7ffa1583b6f60c30762a7ef33e05734
healthz ok after startup; idle 60 s
### docker stats --no-stream mem-before (3 samples, 10 s apart)
mem-before 187.5MiB / 7.676GiB 0.25%
mem-before 187.5MiB / 7.676GiB 0.16%
mem-before 187.5MiB / 7.676GiB 0.21%

### Thu Dec 10 11:30:55 UTC 2026 (working tree: multi-stage Dockerfile + .dockerignore additions)
### time docker build --no-cache -t pubg-oracle-api:after .
sha256:f88489ea19f1db1fd30898efd17c9f193446d3667abc8c71c7ce1dfb8652b1a5

real	6m55.669s
user	0m0.092s
sys	0m0.061s
### docker images pubg-oracle-api
REPOSITORY        TAG       IMAGE ID       SIZE
pubg-oracle-api   after     f88489ea19f1   2.61GB
pubg-oracle-api   before    40ad41924768   2.98GB
bytes=2611789083 user=appuser

### Thu Dec 10 11:39:41 UTC 2026 idle-machine rerun, run 2
### before: time docker build --no-cache -f Dockerfile.before (single-stage, Dockerfile at a08f822)
sha256:bfaf3cbdf73ba07e5c48083687a4116a9411eeb56b40e1a0310fdfcca309ce6f

real	7m50.783s
user	0m0.138s
sys	0m0.169s
### after: time docker build --no-cache -f Dockerfile (multi-stage)
sha256:37905efa973813a9bc584839c6b6a098531ee2cd6e2669b85e4cbcc033979749

real	7m9.890s
user	0m0.077s
sys	0m0.091s
REPOSITORY        TAG       IMAGE ID       SIZE
pubg-oracle-api   after2    37905efa9738   2.61GB
pubg-oracle-api   before2   bfaf3cbdf73b   2.98GB
pubg-oracle-api   after     f88489ea19f1   2.61GB
pubg-oracle-api   before    40ad41924768   2.98GB

### Thu Dec 10 11:55:02 UTC 2026 docker run -d --name mem-before2 -e API_ID=1 -e API_HASH=x -e ADMIN_DASHBOARD_TOKEN=x pubg-oracle-api:before2
healthz ok; idle 60 s
### docker stats --no-stream mem-before2 (3 samples, 10 s apart)
mem-before2 437.8MiB / 7.676GiB 0.15%
mem-before2 437.8MiB / 7.676GiB 0.12%
mem-before2 437.8MiB / 7.676GiB 0.18%
appuser
imports ok
### Thu Dec 10 11:57:07 UTC 2026 docker run -d --name mem-after2 -e API_ID=1 -e API_HASH=x -e ADMIN_DASHBOARD_TOKEN=x pubg-oracle-api:after2
healthz ok; idle 60 s
### docker stats --no-stream mem-after2 (3 samples, 10 s apart)
mem-after2 0B / 0B 0.00%
mem-after2 0B / 0B 0.00%
mem-after2 0B / 0B 0.00%
Error response from daemon: container be272d289eddf28cc841832b7f3407519974d7daef510579b7d94c24db78ed24 is not running

### Thu Dec 10 12:01:54 UTC 2026 run 3: fixed multi-stage Dockerfile (/app owned by appuser); machine otherwise idle
### time docker build --no-cache -t pubg-oracle-api:after3 .
sha256:561b30429b0c245a93716b9d4cda942777506e49ca252788cdc29bbd8dbb9dde

real	7m50.987s
user	0m0.107s
sys	0m0.061s
REPOSITORY        TAG       IMAGE ID       SIZE
pubg-oracle-api   after3    561b30429b0c   2.61GB
pubg-oracle-api   after2    37905efa9738   2.61GB
pubg-oracle-api   before2   bfaf3cbdf73b   2.98GB
pubg-oracle-api   after     f88489ea19f1   2.61GB
pubg-oracle-api   before    40ad41924768   2.98GB
bytes=2611796646 user=appuser

### Thu Dec 10 12:09:57 UTC 2026 bash scripts/evidence/r6_idle_memory.sh before2 after3 3
round 1 r6-before2-1 mem=260.6MiB / 7.676GiB cpu=0.14% user=appuser
round 1 r6-after3-1 mem=399MiB / 7.676GiB cpu=0.24% user=appuser
round 2 r6-before2-2 mem=201.5MiB / 7.676GiB cpu=0.24% user=appuser
round 2 r6-after3-2 mem=216.6MiB / 7.676GiB cpu=0.30% user=appuser
round 3 r6-before2-3 mem=191.4MiB / 7.676GiB cpu=0.24% user=appuser
round 3 r6-after3-3 mem=192MiB / 7.676GiB cpu=0.25% user=appuser
Thu Dec 10 12:16:53 UTC 2026
```

Commands: `time docker build --no-cache -q -t pubg-oracle-api:<tag> .` (run-2 "before2" with `-f` pointing at the `a08f822` Dockerfile), `docker images pubg-oracle-api`, `docker image inspect <tag> --format 'bytes={{.Size}} user={{.Config.User}}'`, and [`scripts/evidence/r6_idle_memory.sh`](../../scripts/evidence/r6_idle_memory.sh) `before2 after3 3` for the alternating memory samples (runs 1–2 used an inline version of the same steps).

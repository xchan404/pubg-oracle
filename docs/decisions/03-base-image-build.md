# Decision 3 — Base image and build design: `python:3.12-slim`, Alpine or distroless?

**Decision question:** Which base image and build layout should the single application image (used by `api`, `bot`, `scheduler`, `mcp`, `agent`) use?

## Alternatives

| | A. `python:3.12-slim` (Debian, glibc), multi-stage | B. `python:3.12-alpine` (musl libc) | C. Distroless Python (`gcr.io/distroless/python3`) |
|---|---|---|---|
| C library | glibc | musl | glibc (Debian-based) |
| Binary wheels for our stack | yes: numpy, pandas, scipy, scikit-learn, LightGBM, XGBoost, CatBoost all ship `manylinux` (glibc) wheels | only where packages publish `musllinux` wheels; otherwise built from source in the image | glibc wheels work, but the image has no shell and no package manager |
| Health checks / debugging | `sh`, `pgrep` (procps) available — our Compose health checks run `python -c ...` and `pgrep` | `sh` available | no shell: `pgrep`-based health checks and `docker exec ... sh` do not work |
| Python version control | official `python:3.12` images | official images | Python version fixed by the distroless image (Debian's Python), not 3.12 on demand |

## Criteria

image size; clean build time; compatibility with the ML wheels; operability (health checks, `docker exec` during incidents — T8); security (non-root, small surface); effort.

## Evidence

| Item | Type | Source |
|---|---|---|
| A single-stage → A multi-stage: image **2.98 GB → 2.61 GB (−366 MB, −12.3 %)** | **measured** | [`docs/evidence/r6-improvements.md`](../evidence/r6-improvements.md) |
| A: clean rebuild 5 m 34 s – 7 m 51 s for both layouts; no measurable difference (download-bound) | **measured** | same file |
| A: idle memory 187–438 MiB for both layouts; no measurable difference | **measured** | same file |
| A: runs as `appuser`; T8 diagnosis used `docker exec`/`docker inspect` and health checks | **measured** | `r6-improvements.md`, [`T8.md`](../aws-evidence/tests/T8.md) |
| B: would need source builds for any package without a `musllinux` wheel → longer builds and a compiler toolchain in the build stage | **estimate** (not built; based on the cited article and our dependency list) | Python Speed article below |
| C: smaller attack surface (no shell, no package manager) | **opinion** backed by the project README | distroless README below |
| B and C were **not built or measured** in this project | — | — |

## Analysis

- **Size:** the bulk of our image is the scientific stack (~2 GB of wheels), not the OS layer. Multi-stage on slim already removed what can be removed without changing dependencies (test suites, caches, `pip`, a duplicated `chown` layer): −12.3 %. The OS layer savings of Alpine or distroless are small next to that, and Alpine could even grow if packages have to be compiled.
- **Build time:** downloads dominate (our three runs varied by about 2 minutes on the same Dockerfile). Alpine source builds would add compile time — the risk is in the wrong direction.
- **Operability:** our health checks use `pgrep` and `python -c`; T8 was diagnosed with `docker exec` and logs. Distroless removes the shell those depend on.
- **Security:** A keeps non-root execution (`appuser`) and a runtime stage without build tools. Distroless would be stronger on surface, at the cost above.

## Conclusion

**Choose A: multi-stage build on `python:3.12-slim`, non-root runtime.** It works with every wheel we use, keeps the health checks and incident tooling, and gave a measured −366 MB. Build time and memory did not change measurably, and we say so.

**Limitations / when to choose differently:** if the ML stack were dropped from the API image (for example, a separate inference service), the OS layer would dominate and distroless (or Alpine, if all wheels exist for musl) would become worth measuring. Swapping `xgboost` for its CPU-only package could cut much more than the base image does, but that is a dependency change, not a base-image decision.

## Sources

- Docker, *Multi-stage builds*: https://docs.docker.com/build/building/multi-stage/
- Docker, *Building best practices* (listed in the brief): https://docs.docker.com/build/building/best-practices/
- Itamar Turner-Trauring, *Using Alpine can make Python Docker builds 50× slower*: https://pythonspeed.com/articles/alpine-docker-python/
- Google, *distroless* README: https://github.com/GoogleContainerTools/distroless

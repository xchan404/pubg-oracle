# Engineering decisions (brief §6)

Three decisions, each with the question, at least two alternatives, criteria, cited sources, evidence labelled **measured / estimated / opinion**, the choice and its limitations.

| # | Decision question | Choice | Record |
|---|---|---|---|
| 1 | Where should the application's relational data live on a single EC2 instance? | PostgreSQL in a separate, unpublished container (vs SQLite file on EBS, vs RDS) | [README → Engineering decision](../../README.md#engineering-decision-postgresql-in-a-separate-unpublished-container) |
| 2 | Database placement: Compose network on the public EC2, or a second EC2 in the private subnet? | Keep the unpublished `db` container on the app instance | [02-database-placement.md](02-database-placement.md) |
| 3 | Base image and build design: `python:3.12-slim` vs Alpine vs distroless | Multi-stage build on `python:3.12-slim` | [03-base-image-build.md](03-base-image-build.md) |

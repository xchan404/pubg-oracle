# Decision 2 — Where does the database run: Compose network on the public EC2, or a second EC2 in the private subnet?

**Decision question:** Should PostgreSQL stay as an unpublished container on the single EC2 instance in the public subnet, or move to a second EC2 instance in the private subnet (no public IP, no NAT Gateway)?

## Alternatives

| | A. `db` container on the app instance (current) | B. Second EC2 in the private subnet |
|---|---|---|
| Placement | public subnet `10.0.1.0/24`, same t3.micro as the app; Compose network only | private subnet `10.0.2.0/24`, no public IP; route table without an IGW route |
| How the app reaches it | `db:5432` on the Docker network (never on a host port) | `10.0.2.x:5432` across the VPC; SG on the DB instance allows 5432 only from the app's SG |
| Internet reachability of the DB | none: no published port, no SG rule for 5432 | none: no public IP and no route to the IGW |
| Getting images/packages | normal (`docker pull` via the IGW) | **none without NAT**: needs a pre-built AMI, or image archives copied from S3 through a gateway VPC endpoint (brief R2 bonus note) |

## Criteria

reachability from the internet; attack surface; what the private subnet adds without NAT; operational effort (patching, image updates, backups); cost on the Learner Lab budget; fit with the brief (R2 core design vs bonus).

## Evidence

| Item | Type | Source |
|---|---|---|
| A: external TCP to 5432 times out from the allowed IP and from a phone hotspot; `docker compose port db 5432` = `:0`; no host listener on 5432; SG has no 5432 rule | **measured** | `docs/aws-evidence/tests/T6.md`, `T6c.md`, `docs/aws-evidence/postgres/05`, `06` |
| A: api → `db:5432` works (allowed path) | **measured** | `docs/aws-evidence/tests/T6.md` row a |
| A: the instance needs swap to run six containers (427 MiB RAM + 391 MiB swap in use) | **measured** | `docs/aws-evidence/postgres/11-t2-logs-sqlite-recheck.md` |
| B: a private-subnet instance cannot pull images or OS packages without NAT or VPC endpoints | brief statement + AWS docs | brief §5 R2; AWS VPC docs (below) |
| B: a second t3.micro roughly doubles instance-hours on the lab budget | **estimate** (same instance type, same hours) | — |
| B would let the DB survive an app-instance compromise better | **opinion** | — |

## Analysis

- **Reachability:** both keep the database off the internet. In A the boundary is two controls on one host (unpublished port + SG without 5432), both measured. In B the boundary is the network itself (no route out, no public IP) plus the SG.
- **Attack surface:** in A, anyone who gets code execution in a container on the app instance is one Docker-network hop from `db`; the host's attack surface is SSH (one /32) and Caddy on 80/443. B removes the database from that host, so an app compromise still has to cross a security group — but the app still holds DB credentials, so data exposure through the app is the same in both.
- **What the private subnet adds without NAT:** isolation by routing (nothing in it can talk to the internet in either direction). The same property makes it hard to operate: no `apt`/`dnf`, no `docker pull`, no `aws s3 cp` to public endpoints unless a gateway endpoint for S3 is added. That is why the brief places the core stack on one public instance and calls the private-subnet database a bonus.
- **Effort and cost:** A has one instance, one Compose file, backups with `scripts/backup_pg.sh`. B adds an AMI pipeline or S3-delivered images, a second instance to patch, and cross-instance backups.

## Conclusion

**Keep A** (current design). It meets the brief's core R2 requirement with two measured isolation controls, costs nothing extra, and fits the single t3.micro budget. B is the better security architecture for a real deployment and stays documented as the next step; the private subnet `10.0.2.0/24` already exists for it.

**Limitations / when to choose B:** if real user data were stored, if the app instance ran untrusted code, or if the course allowed the time for an AMI or S3-endpoint delivery pipeline.

## Sources

- AWS, *Subnets for your VPC* — private subnet = no route to an internet gateway: https://docs.aws.amazon.com/vpc/latest/userguide/configure-subnets.html
- AWS, *Gateway endpoints for Amazon S3* (reach S3 from a private subnet without NAT): https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-s3.html
- Docker, *Networking in Compose* (services reach each other by name; `ports:` publishes to the host): https://docs.docker.com/compose/how-tos/networking/
- CSE363 project brief, §5 R2 (core single-EC2 design and the private-subnet bonus).

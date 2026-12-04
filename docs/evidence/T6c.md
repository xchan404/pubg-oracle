# T6c — SSH from an unauthorized IP (phone hotspot)

> Same file as [../aws-evidence/tests/T6c.md](../aws-evidence/tests/T6c.md).

**Status:** **DONE — PASS** (2026-12-04 16:17 +02:00 / 14:17 UTC)
**Goal:** show that `sg-0a3c55542b8ad80a4` drops SSH (22) from any source outside the allowed `/32` (`196.155.70.181/32`), and that 5432 and 8000 are closed from that network too.
**Input/steps:** laptop on a phone hotspot (public IP `154.187.25.137`, not the allowed one); TCP tests and an SSH attempt to the EC2 public IP `32.202.17.167`; HTTPS control.
**Expected:** 22, 5432, 8000 time out (no reply); HTTPS 443 still works.
**Evidence type:** measured

## Commands

```powershell
(Invoke-RestMethod https://checkip.amazonaws.com).Trim()
Test-NetConnection -ComputerName 32.202.17.167 -Port 22 / 5432 / 8000
ssh -i ~/.ssh/pubg-oracle-key.pem -o ConnectTimeout=10 -o BatchMode=yes ec2-user@32.202.17.167
Resolve-DnsName pubgoracle.duckdns.org / pubg-oracle.duckdns.org
curl.exe --resolve pubgoracle.duckdns.org:443:32.202.17.167 https://pubgoracle.duckdns.org/healthz
```

## Output

```text
# T6c run from phone hotspot
Date: 2026-12-04 16:17:01 +02:00
## 1. source public IP
154.187.25.137
## Test-NetConnection -ComputerName 32.202.17.167 -Port 22
ComputerName  RemotePort TcpTestSucceeded
------------  ---------- ----------------
32.202.17.167         22            False
elapsed_seconds=38.2
## Test-NetConnection -ComputerName 32.202.17.167 -Port 5432
ComputerName  RemotePort TcpTestSucceeded
------------  ---------- ----------------
32.202.17.167       5432            False
elapsed_seconds=35.2
## Test-NetConnection -ComputerName 32.202.17.167 -Port 8000
ComputerName  RemotePort TcpTestSucceeded
------------  ---------- ----------------
32.202.17.167       8000            False
elapsed_seconds=35.1
## ssh -i ~/.ssh/pubg-oracle-key.pem -o ConnectTimeout=10 -o BatchMode=yes ec2-user@32.202.17.167
ssh: connect to host 32.202.17.167 port 22: Connection timed out
## DNS
pubgoracle.duckdns.org -> 3.88.249.194
pubg-oracle.duckdns.org -> 32.202.17.167
## control: curl.exe https://pubgoracle.duckdns.org/healthz
HTTP 000
## control with --resolve (DNS for pubgoracle still stale): {"status":"ok"} HTTP 200
```

## Result: PASS

- From a non-allowed IP, SSH **timed out** (`ssh: connect to host 32.202.17.167 port 22: Connection timed out`; `TcpTestSucceeded False` after 38.2 s). 5432 and 8000 also time out (35.2 s, 35.1 s). Timeouts, not refusals: the security group drops the packets.
- Control: HTTPS from the same hotspot works (`200 {"status":"ok"}` via `--resolve`).
- DNS note: at the time of the test the app domain `pubgoracle.duckdns.org` still resolved to the old `3.88.249.194` (the plain `curl` control returned `HTTP 000`); the record updated that day was `pubg-oracle.duckdns.org` (with a hyphen), a different name.

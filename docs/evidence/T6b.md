# T6b — External connect to the database port (5432)

**Status:** **DONE** (2026-12-04, from the operator laptop)
**Goal:** show that nobody on the internet can open a TCP connection to PostgreSQL on 5432.
**Expected:** the attempt times out (the security group drops packets silently: no reply, no RST).
**Evidence type:** measured

## Commands

```powershell
(Invoke-RestMethod https://checkip.amazonaws.com).Trim()
Test-NetConnection -ComputerName 44.205.251.244 -Port 5432 -WarningAction SilentlyContinue
curl.exe -s -m 10 -o NUL -w "%{exitcode} %{errormsg}" telnet://44.205.251.244:5432
```

## Actual result (2026-12-04 14:58 +02:00)

```text
Source public IP: 196.155.70.181
Target: EC2 public IP 44.205.251.244 (i-0a52583fd325b9e87)

## Test-NetConnection -ComputerName 44.205.251.244 -Port 5432
ComputerName   RemotePort TcpTestSucceeded
------------   ---------- ----------------
44.205.251.244       5432            False
elapsed_seconds=32

## curl.exe -s -m 10 telnet://44.205.251.244:5432 (raw TCP, 10 s limit)
28 Connection timed out after 10001 milliseconds
```

Also on the host: `docker compose port db 5432` → `:0`, `docker port pubg-oracle-db-1` → nothing, `ss -ltn` → no listener on 5432. Security group: no rule covers 5432.

Full outputs: [../aws-evidence/postgres/06-isolation-outside.md](../aws-evidence/postgres/06-isolation-outside.md), [../aws-evidence/postgres/05-isolation-inside.md](../aws-evidence/postgres/05-isolation-inside.md).

## Pass / Fail

**PASS** — timed out, not refused.

Note: this ran from the allowed SSH source IP. The SG has no 5432 rule for any source, so the result holds for every network; repeating it from the hotspot during T6c is a cheap extra check (command included in [T6c.md](T6c.md)).

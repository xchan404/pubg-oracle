# 06 — T6 blocked paths: outside TCP tests

- **Date:** 2026-12-04 14:58 +02:00 (12:58 UTC)
- **Run from:** operator laptop (allowed SSH source IP)
- **Evidence type:** measured (real command output, copied unedited except masking)
- **Result:** PASS — 5432, 8000, 8001 time out (~28–32 s, curl: timed out after 10 s); 443 succeeds

## Commands

```bash
Test-NetConnection -ComputerName 44.205.251.244 -Port 5432|8000|8001|443
curl.exe -s -m 10 telnet://44.205.251.244:5432
aws ec2 describe-security-groups --group-ids sg-0a3c55542b8ad80a4
```

## Output: Test-NetConnection / curl

```text
# Outside TCP tests from the operator laptop
Date: 2026-12-04 14:58:08 +02:00
Source public IP: 196.155.70.181
Target: EC2 public IP 44.205.251.244 (i-0a52583fd325b9e87)

## Test-NetConnection -ComputerName 44.205.251.244 -Port 5432
ComputerName   RemotePort TcpTestSucceeded
------------   ---------- ----------------
44.205.251.244       5432            False
elapsed_seconds=32

## Test-NetConnection -ComputerName 44.205.251.244 -Port 8000
ComputerName   RemotePort TcpTestSucceeded
------------   ---------- ----------------
44.205.251.244       8000            False
elapsed_seconds=27.7

## Test-NetConnection -ComputerName 44.205.251.244 -Port 8001
ComputerName   RemotePort TcpTestSucceeded
------------   ---------- ----------------
44.205.251.244       8001            False
elapsed_seconds=27.5

## Test-NetConnection -ComputerName 44.205.251.244 -Port 443
ComputerName   RemotePort TcpTestSucceeded
------------   ---------- ----------------
44.205.251.244        443             True
elapsed_seconds=9.3

## curl.exe -s -m 10 telnet://44.205.251.244:5432 (raw TCP, 10 s limit)
28 Connection timed out after 10001 milliseconds
```

## Output: security group after (no rule covers 5432, no all-traffic rule)

```text
# aws ec2 describe-security-groups --group-ids sg-0a3c55542b8ad80a4 (after migration)
Fri Dec  4 13:00:06 UTC 2026
-----------------------------------------------
|           DescribeSecurityGroups            |
+--------------------+-------+--------+-------+
|        Cidr        | From  | Proto  |  To   |
+--------------------+-------+--------+-------+
|  0.0.0.0/0         |  80   |  tcp   |  80   |
|  196.155.70.181/32 |  22   |  tcp   |  22   |
|  0.0.0.0/0         |  443  |  tcp   |  443  |
+--------------------+-------+--------+-------+
# rules covering port 5432:
[]
# any rule with protocol -1 (all traffic):
[]
```

## Notes

- Timeouts, not "connection refused": the security group drops the packets silently.
- These tests ran from the allowed IP. That shows the SG has no rule for these ports at all; it does not test
  SSH from a non-allowed IP (T6c, needs another network).

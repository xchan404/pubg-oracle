# T6c — SSH from an unauthorized IP (phone hotspot)

> Same file as [../aws-evidence/tests/T6c.md](../aws-evidence/tests/T6c.md); keep both in step.

**Status:** **NOT YET RUN** (needs a network whose public IP is not `196.155.70.181`)
**Goal:** show that `sg-0a3c55542b8ad80a4` drops SSH (22) from any source outside the allowed `/32`, and that 5432 is closed from that network too.
**Expected:** every attempt **times out** (`Connection timed out` / `TcpTestSucceeded : False` after ~20–30 s). "Connection refused" would mean something answered, which is not expected.
**Target (2026-12-04 13:45 UTC, after the stop/start):** EC2 public IP `32.202.17.167`. Check it first: the IP changes after every lab restart.

## Commands (run on the laptop while connected to the phone hotspot)

```powershell
# 1. prove the source IP is different from the allowed one
(Invoke-RestMethod https://checkip.amazonaws.com).Trim()

# 2. SSH port
Test-NetConnection -ComputerName 32.202.17.167 -Port 22 -WarningAction SilentlyContinue | Select-Object ComputerName,RemotePort,TcpTestSucceeded
ssh -i ~/.ssh/pubg-oracle-key.pem -o ConnectTimeout=10 ec2-user@32.202.17.167

# 3. database port from the same foreign network
Test-NetConnection -ComputerName 32.202.17.167 -Port 5432 -WarningAction SilentlyContinue | Select-Object ComputerName,RemotePort,TcpTestSucceeded

# 4. control: HTTPS still works from the hotspot
curl.exe -s -o NUL -w "%{http_code}`n" https://pubgoracle.duckdns.org/healthz
```

## Output

> **NOT YET RUN.** Paste the real terminal output here after running from the hotspot. Do not fabricate.

```text
<PASTE REAL HOTSPOT OUTPUT HERE>
```

## Result

- **NOT YET RUN.**

# T6b — External Connect to Database Port (5432)

**Status:** **NOT YET RUN**
**Goal:** Verify that AWS Security Group `sg-0a3c55542b8ad80a4` blocks external TCP connections to port 5432 (database port) since no inbound rule exists for it.
**Expected:** Connection attempt times out (SG drops packets silently — no RST, no response).

> **Important:** Run this from your laptop or mobile hotspot — NOT from inside the EC2 instance.

## Steps

1. Note your current public IP:
   ```bash
   curl -s https://checkip.amazonaws.com
   ```

2. Attempt TCP connect to port 5432 on the EC2 public IP:

   **Linux / macOS:**
   ```bash
   nc -zv -w 10 <EC2_PUBLIC_IP> 5432
   ```

   **Windows PowerShell:**
   ```powershell
   Test-NetConnection -ComputerName <EC2_PUBLIC_IP> -Port 5432 -WarningAction SilentlyContinue
   ```

## Expected Result

- **Linux/macOS:** `nc: connect to <IP> port 5432 (tcp) timed out: Operation timed out`
- **Windows:** `TcpTestSucceeded : False` (timeout, no response)

## Actual Result

> **TODO(Mohamed): paste the real terminal output below after running from an external network. Do not fabricate.**

```text
<PASTE REAL OUTPUT HERE>
```

## Date / Time

TODO(Mohamed): fill date and time of test

## Screenshot

TODO(Mohamed): screenshot filename (e.g. `T6b-port5432-timeout.png`)

## Pass / Fail

TODO(Mohamed): PASS or FAIL

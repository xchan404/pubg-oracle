# T6c — SSH from Unauthorized IP (Mobile Hotspot)

**Status:** **NOT YET RUN**
**Goal:** Verify that AWS Security Group `sg-0a3c55542b8ad80a4` (SSH port 22 restricted to the allowed `/32` IP) drops/times out SSH connection attempts from any other public IP (e.g., a mobile hotspot).
**Expected:** Connection attempt times out (`Connection timed out` / `TcpTestSucceeded : False`).

> **Important:** This MUST be run from a phone hotspot (or any network with a different public IP than the one in the SG allow list).

## Steps

1. Connect your laptop to a **mobile hotspot** (different network from your usual one).

2. Confirm your mobile hotspot public IP is **different** from the allowed IP in the SG:
   ```bash
   curl -s https://checkip.amazonaws.com
   ```
   (The allowed IP in `sgr-0851cbc843ec0f10b` is the one configured for SSH. Your hotspot IP should be different.)

3. Attempt SSH with a 10-second connect timeout:

   **Linux / macOS:**
   ```bash
   ssh -i ~/.ssh/pubg-oracle-key.pem -o ConnectTimeout=10 -v ec2-user@<EC2_PUBLIC_IP>
   ```

   **Windows PowerShell:**
   ```powershell
   Test-NetConnection -ComputerName <EC2_PUBLIC_IP> -Port 22
   ```

## Expected Result

- **SSH:** `ssh: connect to host <IP> port 22: Connection timed out`
- **PowerShell:** `TcpTestSucceeded : False` with a timeout

## Actual Result

> **TODO(Mohamed): paste the real terminal output below after running from a mobile hotspot. Do not fabricate.**

```text
<PASTE REAL MOBILE HOTSPOT OUTPUT HERE>
```

## Date / Time

TODO(Mohamed): fill date and time of test

## Screenshot

TODO(Mohamed): screenshot filename (e.g. `T6c-ssh-hotspot-timeout.png`)

## Pass / Fail

TODO(Mohamed): PASS or FAIL

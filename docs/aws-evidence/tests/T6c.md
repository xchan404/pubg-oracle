# T6c — SSH from Unauthorized IP (Mobile Hotspot)

**Status:** **NOT YET RUN**  
**Goal:** Verify that AWS Security Group `sg-0a3c55542b8ad80a4` (SSH port 22 restricted to the allowed `/32` IP) drops/times out SSH connection attempts from any other public IP (e.g., a mobile hotspot).  
**Expected:** Connection attempt times out (`Connection timed out` / `TcpTestSucceeded : False`).

## Commands to Run from Mobile Hotspot

1. Confirm your mobile hotspot public IP is different from the allowed IP in `sg-0a3c55542b8ad80a4`:
   ```bash
   curl -s https://checkip.amazonaws.com
   ```

2. Run SSH with a 10-second connect timeout against the current EC2 public IP:
   ```bash
   ssh -i ~/.ssh/pubg-oracle-key.pem -o ConnectTimeout=10 -v ec2-user@<EC2_PUBLIC_IP>
   ```
   Or from Windows PowerShell:
   ```powershell
   Test-NetConnection -ComputerName <EC2_PUBLIC_IP> -Port 22
   ```

## Output

> **NOT YET RUN** — Paste the real terminal output below after running from a mobile hotspot (do not fabricate).

```text
<PASTE REAL MOBILE HOTSPOT OUTPUT HERE>
```

## Result

- **NOT YET RUN** (pending execution from an external/mobile hotspot network).

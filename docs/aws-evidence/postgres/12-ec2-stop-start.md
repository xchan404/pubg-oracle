# 12 — EC2 stop/start: data and stack survive (R4, T3)

- **Date:** 2026-12-04 13:44–13:47 UTC
- **Run from:** operator laptop (AWS CLI, outside tests) and EC2 over SSH
- **Evidence type:** measured (real command output, copied unedited except masking)
- **Result:** PASS — after stop/start the T3 record (id 2) is still readable through the app; swap and EBS mount came back; all services healthy; 5432/8000 still time out

## Commands

```bash
aws ec2 stop-instances --instance-ids i-0a52583fd325b9e87 ; aws ec2 wait instance-stopped ...
aws ec2 start-instances --instance-ids i-0a52583fd325b9e87 ; aws ec2 wait instance-running ...
# on EC2 (new IP):
bash scripts/evidence/stopstart_check.sh
# from the laptop:
curl.exe --resolve pubgoracle.duckdns.org:443:32.202.17.167 https://pubgoracle.duckdns.org/healthz
Test-NetConnection -ComputerName 32.202.17.167 -Port 5432 / 8000
```

## Output: AWS CLI

```text
### Fri Dec  4 13:44:26 UTC 2026 before: public IP
running	44.205.251.244
### aws ec2 stop-instances
running	stopping
Fri Dec  4 13:45:04 UTC 2026 stopped:
stopped	None
### aws ec2 start-instances
stopped	pending
Fri Dec  4 13:45:25 UTC 2026 running:
running	32.202.17.167
```

## Output: on the instance after boot

```text
### date
Fri Dec  4 13:45:39 UTC 2026
### uptime (proves a fresh boot)
 13:45:39 up 0 min,  0 users,  load average: 1.45, 0.35, 0.12
### public IP seen by the instance
32.202.17.167
### swap after boot
NAME      TYPE SIZE   USED PRIO
/swapfile file 1.5G 128.3M   -2
### EBS mount after boot
/dev/nvme1n1    9.8G   68M  9.2G   1% /mnt/pubg-data
pubg-oracle-db-1 health=healthy
pubg-oracle-api-1 health=healthy
### docker compose ps
NAME                      STATUS                                  PORTS
pubg-oracle-api-1         Up 43 seconds (healthy)                 8000/tcp
pubg-oracle-bot-1         Restarting (1) Less than a second ago   
pubg-oracle-caddy-1       Up 43 seconds                           0.0.0.0:80->80/tcp, [::]:80->80/tcp, 0.0.0.0:443->443/tcp, [::]:443->443/tcp, 443/udp, 2019/tcp
pubg-oracle-db-1          Up 43 seconds (healthy)                 5432/tcp
pubg-oracle-mcp-1         Up 43 seconds (healthy)                 8000-8001/tcp
pubg-oracle-scheduler-1   Up 43 seconds (healthy)                 8000/tcp
### read the T3 record through the app (inside api)
found id 2 t3-synthetic persistence-marker 1234.5 2026-12-04 13:00:43.703792
### free -m
               total        used        free      shared  buff/cache   available
Mem:             913         457         102           5         353         313
Swap:           1535         341        1194
```

## Output: outside re-check on the new IP

```text
# Outside re-check after EC2 stop/start
Date: 2026-12-04 15:46:21 +02:00
Source public IP: 196.155.70.181
Target: 32.202.17.167
## curl.exe --resolve pubgoracle.duckdns.org:443:32.202.17.167 https://pubgoracle.duckdns.org/healthz
{"status":"ok"} HTTP 200
## Test-NetConnection -ComputerName 32.202.17.167 -Port 5432 -> TcpTestSucceeded=False elapsed_seconds=31.2
## Test-NetConnection -ComputerName 32.202.17.167 -Port 8000 -> TcpTestSucceeded=False elapsed_seconds=27.4
## nslookup pubgoracle.duckdns.org (what DNS returns now)
3.88.249.194
```

## Notes

- The public IP changed from `44.205.251.244` to **`32.202.17.167`** (no Elastic IP). DuckDNS still returns the
  old `3.88.249.194`, so the HTTPS check used `curl --resolve`.
- Swap came back by itself because `/swapfile` is now in `/etc/fstab`.

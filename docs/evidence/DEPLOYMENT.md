# Deployment Evidence — EC2 + EBS + Caddy HTTPS

**Status:** **DONE** (2026-11-30)
**Target Instance:** `i-0a52583fd325b9e87` (`pubg-oracle`, `t3.micro`, AWS Account `<account-id>`, `us-east-1`)
**Public IP:** `3.88.249.194`
**Domain:** `pubgoracle.duckdns.org` (DNS `A` record → `3.88.249.194`)
**Security Group:** `sg-0a3c55542b8ad80a4` (`pubg-oracle-sg`)

## 1. Local Verification

- `ruff check .` → `All checks passed!`
- `python -m pytest -q` (Python 3.12) → `221 passed, 1 warning in 13.44s` (`211` core + `10` MCP/auth/scoping/agent)

## 2. Security Group Changes (Before / After)

- **Revoked:** TCP `8000` (`0.0.0.0/0`), stale TCP `22` (`196.155.76.216/32`)
- **Authorized:** TCP `80` (`0.0.0.0/0`), TCP `443` (`0.0.0.0/0`), TCP `22` (`196.155.70.181/32`)
- Full `aws ec2 describe-security-groups` before/after output: [security-group.txt](../aws-evidence/security-group.txt)

## 3. EC2 Build & Stack Status

- Parallel build initially OOM-wedged the `t3.micro` (913 MiB RAM, 0 swap, `/` at 91% from stale images).
- Resolved by pruning old images/build cache (`/` down to 27% used, 5.8 GB free), enabling a `1.5 GiB` `/swapfile`, building `api` sequentially first so `bot`/`scheduler`/`mcp` hit BuildKit cache, pulling `caddy:2`, and updating `.env` with `DOMAIN=pubgoracle.duckdns.org` and generated random `INTERNAL_TOKEN` / `ADMIN_DASHBOARD_TOKEN` / SHA-256 `MCP_TOKENS_JSON`.
- Caddy obtained a Let's Encrypt certificate via ACME HTTP-01 (`certificate obtained successfully, identifier=pubgoracle.duckdns.org, issuer=acme-v02.api.letsencrypt.org-directory`).
- `api`, `mcp`, `scheduler` show **Up (healthy)**; `caddy` is **Up** on `80`/`443` (`api` `8000` and `mcp` `8001` stay internal); `bot` restarts until real Telegram `API_ID`/`BOT_TOKEN` are supplied.
- Full `docker compose ps` and service logs: [deploy.txt](../aws-evidence/deploy.txt)

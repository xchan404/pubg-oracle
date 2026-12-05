#!/usr/bin/env bash
# deploy-app.sh - run ON the Azure VM (as azureuser, sudo available).
# Installs Docker Engine + compose plugin, clones the azure-bonus branch, writes
# a .env with empty Telegram/LLM tokens and a random DB password, then starts
# db + api + mcp + caddy with the Azure override.
#
# Usage on the VM:
#   DOMAIN=pubg-oracle-az.germanywestcentral.cloudapp.azure.com bash deploy-app.sh
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/xchan404/pubg-oracle.git}"
BRANCH="${BRANCH:-azure-bonus}"
APP_DIR="${APP_DIR:-$HOME/pubg-oracle}"
DOMAIN="${DOMAIN:?set DOMAIN to the cloudapp.azure.com FQDN}"

echo "== swap (build headroom) =="
if ! swapon --show | grep -q .; then
  sudo fallocate -l 2G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile >/dev/null
  sudo swapon /swapfile
  grep -q '/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
fi
free -m

echo "== Docker Engine + compose plugin =="
if ! command -v docker >/dev/null 2>&1; then
  sudo apt-get update
  sudo apt-get install -y ca-certificates curl gnupg
  sudo install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
    | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
  sudo chmod a+r /etc/apt/keyrings/docker.gpg
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
    | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
  sudo apt-get update
  sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
docker --version
sudo docker compose version

echo "== repository =="
if [[ ! -d "$APP_DIR/.git" ]]; then
  git clone --branch "$BRANCH" "$REPO_URL" "$APP_DIR"
else
  git -C "$APP_DIR" fetch origin "$BRANCH"
  git -C "$APP_DIR" checkout "$BRANCH"
  git -C "$APP_DIR" pull --ff-only origin "$BRANCH"
fi
cd "$APP_DIR"

echo "== .env (secrets generated on the VM, never printed) =="
if [[ ! -f .env ]]; then
  POSTGRES_PASSWORD=$(openssl rand -hex 24)
  INTERNAL_TOKEN=$(openssl rand -hex 16)
  umask 077
  cat > .env <<EOF
API_ID=
API_HASH=
TELEGRAM_SESSION_NAME=pubg_scraper_session
BOT_TOKEN=
MY_CHAT_ID=
MIN_PROFIT_THRESHOLD=300
TARGET_CHATS=
POSTGRES_USER=pubg
POSTGRES_DB=pubg_oracle
POSTGRES_PASSWORD=$POSTGRES_PASSWORD
DATABASE_URL=
INTERNAL_TOKEN=$INTERNAL_TOKEN
ADMIN_DASHBOARD_TOKEN=
SCHEDULER_INTERVAL_MINUTES=360
ALLOWED_ORIGINS=https://$DOMAIN
S3_BUCKET=
AWS_REGION=
DOMAIN=$DOMAIN
MCP_TOKENS_JSON=[]
MCP_TOKENS_FILE=
MCP_URL=http://mcp:8001/mcp
MCP_AGENT_TOKEN=
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
LLM_API_KEY=
LLM_BASE_URL=
EOF
  chmod 600 .env
  echo ".env written (mode 600)"
else
  echo ".env already exists; left unchanged"
fi

echo "== /data ownership =="
sudo mkdir -p /data/postgres /data/models /data/data /data/sessions /data/backups
sudo chown -R 999:999 /data/postgres
sudo chmod 700 /data/postgres
sudo chown -R 1000:1000 /data/models /data/data /data/sessions /data/backups

echo "== build + up (db, api, mcp, caddy) =="
sudo docker compose -f docker-compose.yml -f compose.azure.yaml up -d --build

echo "== status =="
sudo docker compose -f docker-compose.yml -f compose.azure.yaml ps

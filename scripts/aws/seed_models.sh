#!/usr/bin/env bash
# One-time seeding of the model files into the EBS bind mount (/mnt/pubg-data/models).
# Run from the repo root on EC2 BEFORE the first docker compose up.
#
# The *.pkl model files are not in git (since 2026-12-10). Sources, in order:
#   1. models/*.pkl already in this checkout (e.g. copied by hand),
#   2. s3://$S3_BUCKET/models/ (uploaded by the team; read with the instance role, no keys).
# Input: S3_BUCKET in the environment or in .env. Expected: "seeded models into ..." or "already present".
# Idempotent: skips if any *.pkl already exists in the destination.
set -euo pipefail

DEST=/mnt/pubg-data/models
sudo mkdir -p "$DEST"

if ls "$DEST"/*.pkl >/dev/null 2>&1; then
  echo "models already present in $DEST - skipping seed"
  exit 0
fi

if ls models/*.pkl >/dev/null 2>&1; then
  sudo cp -n models/* "$DEST"/
else
  if [[ -z "${S3_BUCKET:-}" && -f .env ]]; then
    S3_BUCKET=$(grep -E '^S3_BUCKET=' .env | cut -d= -f2 || true)
  fi
  : "${S3_BUCKET:?no models/*.pkl in the checkout and S3_BUCKET is not set}"
  sudo cp -n models/*.json "$DEST"/ 2>/dev/null || true
  sudo aws s3 cp "s3://$S3_BUCKET/models/" "$DEST"/ --recursive --exclude "*" --include "*.pkl" --only-show-errors
fi
sudo chown -R 1000:1000 "$DEST"
ls "$DEST"/*.pkl >/dev/null 2>&1 || { echo "no *.pkl found after seeding" >&2; exit 1; }
echo "seeded models into $DEST"

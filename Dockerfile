# PUBG Oracle — multi-service image (api / bot / scheduler / mcp / agent)
# Multi-stage build:
#   builder  installs the Python dependencies into a virtualenv (/opt/venv) and
#            strips files the runtime never loads (bundled test suites, caches);
#   runtime  is a fresh python:3.12-slim with only the runtime system packages,
#            the virtualenv and the application code, running as a non-root user.
# Health checks and restart policies stay in docker-compose.yml.

# ---------- builder ----------
FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
    # Third-party test suites and byte-code caches are never imported at runtime.
    && find /opt/venv/lib/python3.12/site-packages -depth -type d \
         \( -name tests -o -name test -o -name __pycache__ \) -prune -exec rm -rf {} + \
    && rm -rf /opt/venv/lib/python3.12/site-packages/pip /opt/venv/lib/python3.12/site-packages/setuptools

# ---------- runtime ----------
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Runtime system packages only: procps (pgrep in health checks), libgomp1 (LightGBM/XGBoost OpenMP)
RUN apt-get update && apt-get install -y --no-install-recommends procps libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd -m -u 1000 appuser \
    && install -d -o appuser -g appuser /app /app/data /app/sessions /app/logs
# /app itself belongs to appuser: config.py creates logs/ and data/ subfolders at import time.

WORKDIR /app
COPY --from=builder /opt/venv /opt/venv

# Code + artifacts needed by all services, owned by the non-root user at copy time
# (no separate chown layer that would duplicate /app).
COPY --chown=appuser:appuser config.py main.py ./
COPY --chown=appuser:appuser config/ ./config/
COPY --chown=appuser:appuser parser/ ./parser/
COPY --chown=appuser:appuser schemas/ ./schemas/
COPY --chown=appuser:appuser ml/ ./ml/
COPY --chown=appuser:appuser intelligence/ ./intelligence/
COPY --chown=appuser:appuser api/ ./api/
COPY --chown=appuser:appuser database/ ./database/
COPY --chown=appuser:appuser bot/ ./bot/
COPY --chown=appuser:appuser ops/ ./ops/
COPY --chown=appuser:appuser services/ ./services/
COPY --chown=appuser:appuser scraper/ ./scraper/
COPY --chown=appuser:appuser scripts/ ./scripts/
COPY --chown=appuser:appuser models/ ./models/
COPY --chown=appuser:appuser mcp_server/ ./mcp_server/
COPY --chown=appuser:appuser agent/ ./agent/

USER appuser

EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]

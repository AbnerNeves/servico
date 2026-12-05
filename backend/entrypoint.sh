#!/bin/sh
set -e

echo "[api] Executando migrations Alembic..."
alembic upgrade head

echo "[api] Executando seed inicial idempotente..."
python -m app.seed

echo "[api] Iniciando servidor Uvicorn..."
exec uvicorn app.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --proxy-headers \
  --forwarded-allow-ips="${FORWARDED_ALLOW_IPS:-*}"

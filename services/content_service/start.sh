#!/bin/sh
# Container entrypoint for content-service.
#
# - Listens on $PORT when the host sets it (Render does), else 8000 (docker compose / local).
# - Applies Alembic migrations first only when RUN_MIGRATIONS=true. Render sets this,
#   because its free plan has no separate pre-deploy step. Safe with a single instance;
#   with several replicas, run migrations as one separate step instead, so the
#   replicas don't race each other.
set -e

if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
    echo "Running database migrations..."
    alembic upgrade head
fi

exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"

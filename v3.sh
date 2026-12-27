#!/bin/sh
set -eu
cd "$(dirname "$0")"
case "${1:-}" in
  stop) exec docker compose stop db ;;
  start)
    docker compose up -d --wait db
    export CLIENT_REPOSITORY=postgres
    export V3_DATABASE_URL="postgresql+psycopg://demo:${POSTGRES_PASSWORD}@127.0.0.1:${V3_PORT:-55432}/demo"
    uv run --locked alembic upgrade head
    exec uv run --locked uvicorn app.main:app --host "${API_HOST:-127.0.0.1}" --port "${API_PORT:-8000}" ;;
  *) exit 2 ;;
esac

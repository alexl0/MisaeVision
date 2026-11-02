#!/usr/bin/env bash
# Arranca la API en modo desarrollo (puerto 8001) contra la BD de desarrollo.
# Uso:   scripts/dev-api.sh
# Variables opcionales: MISAE_DB_DSN, DEV_PORT
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

export MISAE_DB_DSN="${MISAE_DB_DSN:-host=localhost dbname=misaevision_dev user=misae password=misae}"
PORT="${DEV_PORT:-8001}"

echo "→ API dev en http://localhost:${PORT}"
echo "  DSN: ${MISAE_DB_DSN}"
exec "$ROOT/venv/bin/uvicorn" main:app --host 127.0.0.1 --port "$PORT" --reload

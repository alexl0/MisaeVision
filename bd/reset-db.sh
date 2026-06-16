#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "=== Parando contenedor ==="
docker compose down -v 2>/dev/null || true

echo "=== Iniciando BD limpia ==="
docker compose up -d

echo "=== Esperando a que Postgres acepte conexiones ==="
for i in $(seq 1 30); do
  if docker compose exec -T db pg_isready -U misae -d misaevision >/dev/null 2>&1; then
    echo "Ok!"
    break
  fi
  sleep 1
done

echo "=== Listo. BD vacía en localhost:5432 (schema.sql aplicado automáticamente) ==="
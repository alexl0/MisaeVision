#!/usr/bin/env bash
# Arranca el frontend en modo desarrollo (Vite) apuntando a la API de dev (:8001).
# Uso:   scripts/dev-frontend.sh
# Variables opcionales: VITE_API_TARGET
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/frontend"

export VITE_API_TARGET="${VITE_API_TARGET:-http://localhost:8001}"

echo "→ Frontend dev (Vite) → API ${VITE_API_TARGET}"
exec npm run dev

#!/usr/bin/env bash
# Arranca el frontend en modo desarrollo (Vite) apuntando a la API de dev (:8001).
# Uso:   scripts/dev-frontend.sh
# Variables opcionales: VITE_API_TARGET
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/frontend"

export VITE_API_TARGET="${VITE_API_TARGET:-http://localhost:8001}"

echo "→ Frontend dev (Vite) → API ${VITE_API_TARGET}"

# Invocar Vite directamente con --root explícito: `npm run dev` puede resolver
# el proyecto al repo principal cuando node_modules es un symlink (worktree).
VITE_BIN="$ROOT/frontend/node_modules/.bin/vite"
if [ -x "$VITE_BIN" ]; then
  exec "$VITE_BIN" "$ROOT/frontend"
else
  exec npm run dev
fi

#!/usr/bin/env bash
# Instala y arranca los servicios de producción (API + túnel) como servicios
# de usuario de systemd, y activa linger para que arranquen al encender el PC.
#
#   ./scripts/install-services.sh
#
# Requisitos: ~/.cloudflared/config.yml (túnel con nombre) y venv instalado.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$HOME/.config/systemd/user"
mkdir -p "$DEST"

if [ ! -f "$HOME/.cloudflared/config.yml" ]; then
  echo "Falta ~/.cloudflared/config.yml. Ver SETUP.md §7 (túnel con nombre)." >&2
  exit 1
fi
if [ ! -x "$REPO/venv/bin/uvicorn" ]; then
  echo "Falta el venv en $REPO/venv (ver SETUP.md §3)." >&2
  exit 1
fi

cp "$REPO/systemd/cloudflared.service" "$DEST/"
cp "$REPO/systemd/misaevision-api.service" "$DEST/"

systemctl --user daemon-reload
systemctl --user enable --now misaevision-api.service cloudflared.service

# Arrancar al encender sin iniciar sesión.
if ! loginctl show-user "$USER" 2>/dev/null | grep -q "Linger=yes"; then
  loginctl enable-linger "$USER" 2>/dev/null || \
    echo "No se pudo activar linger. Ejecuta: sudo loginctl enable-linger $USER"
fi

sleep 6
echo "--- estado ---"
systemctl --user is-active misaevision-api.service cloudflared.service
curl -fsS -o /dev/null http://localhost:8000/api/health && echo "API local: ok"
curl -fsS -o /dev/null --max-time 20 https://misaevision.com/api/health \
  && echo "Público: ok" || echo "Público: revisa el túnel (cloudflared tunnel list)"

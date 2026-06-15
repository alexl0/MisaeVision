#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PUBLIC_REPO="$(cd "$SCRIPT_DIR/.." && pwd)"

if [ -x "$PUBLIC_REPO/venv/bin/python3" ]; then
  VENV_PYTHON="$PUBLIC_REPO/venv/bin/python3"
else
  VENV_PYTHON="$(command -v python3)"
fi

echo "PUBLIC_REPO: $PUBLIC_REPO"
echo "VENV_PYTHON: $VENV_PYTHON"
echo ""

mkdir -p ~/.config/systemd/user/

sed -e "s|{{PUBLIC_REPO}}|$PUBLIC_REPO|g" \
    -e "s|{{VENV_PYTHON}}|$VENV_PYTHON|g" \
    "$SCRIPT_DIR/template.service" > "$SCRIPT_DIR/misaevision-daily.service"

cp "$SCRIPT_DIR/misaevision-daily.service" ~/.config/systemd/user/
cp "$SCRIPT_DIR/misaevision-daily.timer" ~/.config/systemd/user/

echo "Installed misaevision-daily.{service,timer}"
echo ""
echo "Enable:"
echo "  systemctl --user daemon-reload"
echo "  systemctl --user enable --now misaevision-daily.timer"
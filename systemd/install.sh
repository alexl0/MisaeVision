#!/usr/bin/env bash
set -euo pipefail

# MisaeVision systemd installer
# Generates .service files from template with the correct paths for this machine

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PUBLIC_REPO="$(cd "$SCRIPT_DIR/.." && pwd)"

# Detect paths — override with env vars if needed
SCRAPERS_DIR="${MISAEVISION_SCRAPERS_DIR:-$(cd "$PUBLIC_REPO/../MisaeVision-scrapers" 2>/dev/null && pwd)}"

# Prefer venv python if it exists side-by-side; fallback to system python3
if [ -z "${MISAEVISION_VENV_PYTHON:-}" ]; then
  if [ -x "$PUBLIC_REPO/venv/bin/python3" ]; then
    VENV_PYTHON="$PUBLIC_REPO/venv/bin/python3"
  else
    VENV_PYTHON="$(command -v python3)"
  fi
else
  VENV_PYTHON="$MISAEVISION_VENV_PYTHON"
fi

if [ ! -d "$SCRAPERS_DIR" ]; then
  echo "ERROR: Scrapers directory not found at $SCRAPERS_DIR"
  echo "Set MISAEVISION_SCRAPERS_DIR or clone the private repo"
  exit 1
fi

if [ ! -x "$VENV_PYTHON" ]; then
  echo "ERROR: Python not found at $VENV_PYTHON"
  echo "Set MISAEVISION_VENV_PYTHON or create a venv"
  exit 1
fi

echo "SCRAPERS_DIR: $SCRAPERS_DIR"
echo "VENV_PYTHON:  $VENV_PYTHON"
echo ""

# Scrapers and their descriptions
declare -A SCRAPERS=(
  ["mercadona"]="Mercadona daily scrape"
  ["alimerka"]="Alimerka daily scrape"
  ["lidl"]="Lidl daily price scrape"
  ["eroski"]="Eroski daily price scrape"
  ["familia"]="Familia Online daily price scrape"
  ["alcampo"]="Alcampo daily scrape"
  ["bonpreu"]="Bon Preu daily price scrape"
  ["aldi"]="Aldi daily price scrape"
  ["gadisline"]="Gadisline daily price scrape"
  ["masymas"]="Masymas daily price scrape"
)

mkdir -p ~/.config/systemd/user/

for name in "${!SCRAPERS[@]}"; do
  desc="${SCRAPERS[$name]}"
  svc="$SCRIPT_DIR/misaevision-${name}.service"

  sed -e "s|{{NAME}}|$name|g" \
      -e "s|{{DESCRIPTION}}|$desc|g" \
      -e "s|{{SCRAPERS_DIR}}|$SCRAPERS_DIR|g" \
      -e "s|{{VENV_PYTHON}}|$VENV_PYTHON|g" \
      "$SCRIPT_DIR/template.service" > "$svc"

  echo "Generated: $(basename $svc)"

  cp "$svc" ~/.config/systemd/user/
  cp "$SCRIPT_DIR/misaevision-${name}.timer" ~/.config/systemd/user/ 2>/dev/null || true
done

echo ""
echo "All files copied to ~/.config/systemd/user/"
echo "Reload and enable timers:"
echo "  systemctl --user daemon-reload"
echo "  systemctl --user enable --now misaevision-mercadona.timer"
echo "  # ... repeat for each timer you want active"

# Setup

## Prerequisites

- **PostgreSQL 16+** (`sudo pacman -S postgresql`)
- **Python 3.11+** (system)

## Database setup

```bash
sudo -u postgres initdb --locale=C.UTF-8 -D /var/lib/postgres/data
sudo systemctl enable --now postgresql
sudo -u postgres psql -c "CREATE USER misae WITH PASSWORD 'misae';"
sudo -u postgres psql -c "CREATE DATABASE misaevision OWNER misae;"
PGPASSWORD=misae psql -h localhost -U misae -d misaevision -f schema.sql
```

## Python venv

```bash
python3 -m venv venv
venv/bin/pip install psycopg2-binary requests uvicorn fastapi
```

## Seed Mercadona data

```bash
venv/bin/python3 sources/mercadona.py
```

## Scrape Alimerka

Requires a one-time interactive login via Chromium (gstack browse):

```bash
# Open browser, login as guest with CP 33400
B="$HOME/.config/opencode/skills/gstack/browse/dist/browse"
$B goto "https://www.alimerkaonline.es/"
$B click "a.js-open-guest"
$B fill "#zipCode" "33400"
$B click "button.js-check-zipcode"

# Export cookies
$B cookies > /tmp/ali_cookies.json

# Scrape all categories
venv/bin/python3 sources/alimerka.py /tmp/ali_cookies.json
```

## Run FastAPI backend

```bash
venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
```

## API endpoints

- `GET /health` — server status
- `GET /supermarkets` — list of supermarkets with data
- `GET /search?q=leche&supermarket=alimerka&limit=20` — search products
- `GET /products/{id}` — product detail with price history
# Setup

## Prerequisites

- **PostgreSQL 16+** (`sudo pacman -S postgresql`)
- **Python 3.11+** (system)
- **RapidAPI account** with mariodi84's Spain Supermarket Prices API subscribed (BASIC tier = $0/mo)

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

## Run Mercadona data source

```bash
venv/bin/python3 sources/mercadona.py
```

## Run FastAPI backend

```bash
venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
```

## API key

Get your key from RapidAPI → spain-supermarket-prices → API Key. Then:

```bash
export RAPIDAPI_KEY=your_key_here
```

## Ingest products

```bash
RAPIDAPI_KEY=$KEY venv/bin/python3 ingest.py
```

## Fetch prices

```bash
RAPIDAPI_KEY=$KEY venv/bin/python3 fetch_prices.py
```
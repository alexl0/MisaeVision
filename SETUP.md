# Setup

Complete guide to set up and run MisaeVision on Arch Linux from scratch.

## 1. Prerequisites

```bash
# PostgreSQL 16+
sudo pacman -S postgresql

# Python 3.11+ (system) + pip
sudo pacman -S python python-pip

# Optional: PostgreSQL dev headers (needed if psycopg2 fails to build)
sudo pacman -S postgresql-libs
```

Verify Python version:
```bash
python3 --version   # must be 3.11+
```

## 2. PostgreSQL Setup

```bash
# Initialize database cluster (one-time)
sudo -u postgres initdb --locale=C.UTF-8 -D /var/lib/postgres/data

# Enable and start PostgreSQL
sudo systemctl enable --now postgresql

# Create user and database
sudo -u postgres psql -c "CREATE USER misae WITH PASSWORD 'misae';"
sudo -u postgres psql -c "CREATE DATABASE misaevision OWNER misae;"

# Apply schema
PGPASSWORD=misae psql -h localhost -U misae -d misaevision -f schema.sql
```

Verify the schema was applied:
```bash
PGPASSWORD=misae psql -h localhost -U misae -d misaevision -c "\dt"
# Should show: stores, categories, products, prices, users
```

## 3. Python Virtual Environment

```bash
# Create venv (run from project root: /home/al/Projects/MisaeVision)
python3 -m venv venv

# Install dependencies
venv/bin/pip install psycopg2-binary requests uvicorn fastapi

# Verify
venv/bin/pip list
```

## 4. Scrape Mercadona (Free API, No Rate Limits)

Mercadona has a public API at `https://tienda.mercadona.es/api/`. No API key, no registration needed.

```bash
# Scrape all 4,355 products across all categories
venv/bin/python3 sources/mercadona.py
```

Expected output:
```
=== Mercadona data source ===
Category: Carnicería
Category: Pescadería
...
Done. Mercadona: 4355 products, 4355 prices
```

This is safe to run daily — it upserts products and inserts new prices with `captured_at` timestamps.

## 5. Scrape Alimerka (Auto-Login, No Browser Needed)

Alimerka runs on Salesforce Demandware. The scraper auto-logins as a guest using zip code `33400`. No Chromium or cookies required.

### Single category (test):
```bash
venv/bin/python3 sources/alimerka.py -c 101 -n Alimentación -m 3
```

### All 27 categories (full scrape, ~7,345 products):
```bash
venv/bin/python3 sources/alimerka.py --all
```

### Daily refresh (clean old data + scrape all categories):
```bash
venv/bin/python3 sources/alimerka.py --daily
```

The `--daily` flag:
1. Deletes all existing Alimerka products and prices from the DB
2. Scrapes all 27 categories from scratch
3. This ensures no stale products linger (Alimerka's catalog changes frequently)

### Command reference:

| Flag | Shorthand | Description |
|------|-----------|-------------|
| `--cookies FILE` | | Load cookies from JSON file (optional, auto-login used if omitted) |
| `--category ID` | `-c` | Category ID to scrape (default: `alimerka-148` = Ofertas) |
| `--name NAME` | `-n` | Category name for display (default: "Ofertas") |
| `--max-pages N` | `-m` | Max pages to scrape per category (omit for all) |
| `--all` | `-a` | Scrape all 27 categories |
| `--clean` | | Delete old Alimerka data before scraping |
| `--daily` | | `--clean` + `--all` combined for cron |

## 6. Run FastAPI Backend

```bash
# Start server
venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
```

Server runs at `http://0.0.0.0:8000`. Auto-generated Swagger docs at `http://localhost:8000/docs`.

## 7. API Endpoints

| Method | Path | Description | Example |
|--------|------|-------------|---------|
| GET | `/health` | Server status | `curl http://localhost:8000/health` |
| GET | `/supermarkets` | List supermarkets with data | `curl http://localhost:8000/supermarkets` |
| GET | `/search?q=leche&limit=20` | Search products | `curl "http://localhost:8000/search?q=leche&limit=5"` |
| GET | `/search?q=leche&supermarket=alimerka` | Search with filter | `curl "http://localhost:8000/search?q=leche&supermarket=alimerka"` |
| GET | `/products/{id}` | Product detail + price history | `curl http://localhost:8000/products/<uuid>` |

### Quick smoke test:
```bash
# Health check
curl http://localhost:8000/health
# → {"status":"ok"}

# List supermarkets
curl http://localhost:8000/supermarkets
# → {"supermarkets":["alimerka","mercadona"]}

# Search
curl "http://localhost:8000/search?q=leche&limit=3"
# → {"query":"leche","results":[...],"count":3}
```

## 8. Daily Cron with Systemd Timers

Two files go in `~/.config/systemd/user/`:

### `~/.config/systemd/user/misaevision-mercadona.service`
```
[Unit]
Description=MisaeVision Mercadona daily scrape

[Service]
Type=oneshot
WorkingDirectory=/home/al/Projects/MisaeVision
ExecStart=/home/al/Projects/MisaeVision/venv/bin/python3 sources/mercadona.py
```

### `~/.config/systemd/user/misaevision-mercadona.timer`
```
[Unit]
Description=Daily Mercadona price update at 6AM

[Timer]
OnCalendar=daily
FixedRandomDelay=yes
RandomizedDelaySec=1800

[Install]
WantedBy=timers.target
```

### `~/.config/systemd/user/misaevision-alimerka.service`
```
[Unit]
Description=MisaeVision Alimerka daily scrape

[Service]
Type=oneshot
WorkingDirectory=/home/al/Projects/MisaeVision
ExecStart=/home/al/Projects/MisaeVision/venv/bin/python3 sources/alimerka.py --daily
```

### `~/.config/systemd/user/misaevision-alimerka.timer`
```
[Unit]
Description=Daily Alimerka price update at 6:30AM

[Timer]
OnCalendar=daily
FixedRandomDelay=yes
RandomizedDelaySec=1800

[Install]
WantedBy=timers.target
```

Enable and start:
```bash
systemctl --user daemon-reload
systemctl --user enable --now misaevision-mercadona.timer
systemctl --user enable --now misaevision-alimerka.timer

# Verify
systemctl --user list-timers
```

The `RandomizedDelaySec=1800` spreads load so both scrapers don't hit at the exact same second.

## 9. Checking the Database

```bash
# Connect and explore
PGPASSWORD=misae psql -h localhost -U misae -d misaevision

# Inside psql:
\dt                        # list tables
SELECT COUNT(*) FROM products;                     # total products
SELECT supermarket, COUNT(*) FROM products GROUP BY supermarket;  # per-chain
SELECT * FROM stores;                              # stores
SELECT * FROM prices ORDER BY captured_at DESC LIMIT 5;  # latest prices
SELECT * FROM products WHERE is_promotion = true LIMIT 10;  # promos
```

### Useful queries:
```sql
-- Products with their latest price
SELECT p.name, p.supermarket, pr.price, pr.is_promotion, pr.captured_at
FROM products p
JOIN prices pr ON pr.product_id = p.id
WHERE p.name ILIKE '%leche%'
ORDER BY p.name, pr.captured_at DESC;

-- Price history for a product
SELECT pr.price, pr.is_promotion, pr.promotion_details, pr.captured_at, s.chain
FROM prices pr
JOIN stores s ON pr.store_id = s.id
WHERE pr.product_id = '<uuid>'
ORDER BY pr.captured_at DESC;

-- Current promotions
SELECT p.name, p.supermarket, pr.price, pr.promotion_details, pr.captured_at
FROM prices pr
JOIN products p ON pr.product_id = p.id
WHERE pr.is_promotion = true
ORDER BY pr.captured_at DESC
LIMIT 20;
```

## 10. File Structure

```
MisaeVision/
├── SETUP.md              ← This file
├── SYSTEM.md             ← System documentation
├── schema.sql            ← PostgreSQL schema (5 tables)
├── main.py               ← FastAPI backend (search, detail, supermarkets, health)
├── sources/
│   ├── mercadona.py      ← Mercadona free API scraper (~4,355 products)
│   └── alimerka.py       ← Alimerka Demandware scraper (~7,345 products)
├── venv/                 ← Python virtual environment (not committed)
├── README.md             ← Project overview
├── ARCHITECTURE.md       ← System architecture and design decisions
├── CONTEXT.md            ← AI planning methodology
├── DECISIONS.md          ← Engineering decisions log
├── HISTORY.md            ← Project history narrative
├── TASKS.md              ← Active tasks and backlog
├── REFERENCE.md          ← Reference catalog of related projects
├── AGENTS.md             ← Instructions for coding agents
└── opencode.jsonc        ← opencode AI agent configuration
```

## 11. Troubleshooting

### `psycopg2` fails to install
```bash
# Install build deps and try again
sudo pacman -S postgresql-libs python-psycopg2
venv/bin/pip install --force-reinstall psycopg2-binary
```

### PostgreSQL won't start
```bash
# Check logs
journalctl -u postgresql --no-pager -n 50

# Re-init if corrupted
sudo systemctl stop postgresql
sudo mv /var/lib/postgres/data /var/lib/postgres/data.old
sudo -u postgres initdb --locale=C.UTF-8 -D /var/lib/postgres/data
sudo systemctl start postgresql
# Then re-run the CREATE USER, CREATE DATABASE, and schema steps
```

### Scraper fails with "connection refused"
Ensure PostgreSQL is running:
```bash
sudo systemctl status postgresql
```

### Alimerka returns empty products
The session may have expired. The auto-login (`--daily` mode) handles this automatically. If you're using `--cookies`, regenerate them.

### Port 8000 already in use
```bash
# Find and kill the process
lsof -i :8000
kill <PID>
# Or use a different port
venv/bin/uvicorn main:app --host 0.0.0.0 --port 8001
```
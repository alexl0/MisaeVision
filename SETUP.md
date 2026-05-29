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

## 7.1 Playwright + Chromium (for Lidl flyers)

Lidl flyers require headed Chromium to render at 2x resolution. Install:

```bash
# Install Playwright in the project venv
venv/bin/pip install playwright

# Install Chromium for Playwright
venv/bin/python3 -m playwright install chromium

# Verify
venv/bin/python3 -c "from playwright.sync_api import sync_playwright; print('OK')"
```

Note: First run of `lidl_flyers.py` downloads ~500MB of flyer images to `~/.local/share/misaevision/flyers/`.

## 7.2 Scraper Maintenance Guide

If any scraper breaks tomorrow, here's what to know to fix it:

### Mercadona (`sources/mercadona.py`)
- **Method**: Public REST API at `https://tienda.mercadona.es/api/`. No auth needed.
- **Failure mode**: API endpoint changes. Check browser DevTools → Network tab on `tienda.mercadona.es` for new API URLs.
- **Recovery**: Visit `tienda.mercadona.es`, open DevTools, search JS bundles for `api/` URLs. Update `BASE_URL` in the script.

### Alimerka (`sources/alimerka.py`)
- **Method**: Salesforce Demandware Commerce Cloud API. Auto-login via `Stores-FindByZipcode` (guest, zip 33400). Session regenerated every run.
- **Failure mode 1**: Demandware API version change → `Search-UpdateGrid` endpoint URL changes.
- **Failure mode 2**: `Stores-FindByZipcode` response format changes → login fails.
- **Recovery**: Open `compraonline.alimerka.es` in browser → DevTools → Network → search for `Search-UpdateGrid` → update URL pattern in `_fetch_category()`.

### Alcampo (`sources/alcampo.py`)
- **Method**: **SSR (Server-Side Rendering)**. Not an API. The server renders HTML with all product data embedded in `<script>window.__INITIAL_STATE__ = {...}</script>`. Extracted with `json.JSONDecoder.raw_decode()`.
- **Why SSR?**: The backend API at `compraonline.alcampo.es/*` returns 403 (CloudFront WAF). API calls don't work — only the SSR HTML has data.
- **Failure mode 1**: `__INITIAL_STATE__` variable name changes → `parse_state()` returns None. View page source, find the new variable.
- **Failure mode 2**: They switch to client-side rendering (loading products via JS instead of SSR) → `__INITIAL_STATE__` disappears. Would need Playwright.
- **Failure mode 3**: `productEntities` key name changes → `_fetch_products()` finds 0. Parse the state JSON and find the new key path.
- **Recovery**: `curl https://www.compraonline.alcampo.es/categories/aceite/A1001 | grep INITIAL_STATE`. Compare JSON keys with the script.

### Lidl deals (`sources/lidl.py`)
- **Method**: Regex extraction from SSR homepage HTML. ~9 Deal of the Day products embedded as escaped JSON in `data-grid-data` attributes.
- **Failure mode**: HTML attribute name or JSON structure changes → regex finds nothing.
- **Recovery**: View `lidl.es` page source → search for `"erpNumber"` or `"price"` → find the new container → update regex.
- **Note**: Only ~9 products. Full catalogue loads via Vue 3 JS SPA. API is not publicly exposed.

### Lidl flyers (`sources/lidl_flyers.py`)
- **Method**: Playwright + headless Chromium. Navigates to `/view/flyer/page/N` at 2x retina viewport (2400x2400px) and screenshots the `.img` element.
- **Requires**: `venv/bin/python3 -m playwright install chromium`
- **Failure mode 1**: CSS class names change (`.stepper`, `.page--current-1 .img`) → pagination or screenshot logic breaks.
- **Failure mode 2**: Schwarz/Lidl adds bot detection → Playwright gets blocked.
- **Recovery**: Open a flyer URL in headed Chromium → inspect elements → update selectors in the script.
- **State file**: `~/.local/share/misaevision/flyers.json` tracks downloaded flyers. Delete entries to force re-download.

## 8. Daily Cron with Systemd Timers

All timer files live in `systemd/` in the repo. Install by copying to `~/.config/systemd/user/`:

```bash
cp systemd/*.service systemd/*.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now misaevision-mercadona.timer misaevision-alimerka.timer misaevision-lidl.timer misaevision-alcampo.timer
systemctl --user list-timers
```

### Schedule

| Timer | Time | What it runs |
|-------|------|-------------|
| `misaevision-mercadona.timer` | 06:00 | `sources/mercadona.py` |
| `misaevision-alimerka.timer` | 06:15 | `sources/alimerka.py --daily` (clean + rescrape all) |
| `misaevision-lidl.timer` | 06:15 | `sources/lidl.py` + `sources/lidl_flyers.py` (deals + flyers) |
| `misaevision-alcampo.timer` | 06:30 | `sources/alcampo.py --daily` (clean + rescrape all) |

### File content (for reference)

All `.service` and `.timer` files are in `systemd/`:

```
systemd/
├── misaevision-mercadona.service
├── misaevision-mercadona.timer
├── misaevision-alimerka.service
├── misaevision-alimerka.timer
├── misaevision-lidl.service
├── misaevision-lidl.timer
├── misaevision-alcampo.service
└── misaevision-alcampo.timer
```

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
│   ├── mercadona.py      ← Mercadona free API scraper (~4,323 products)
│   ├── alimerka.py       ← Alimerka Demandware scraper (~7,349 products)
│   ├── alcampo.py        ← Alcampo SSR scraper (~10,859 products)
│   ├── lidl.py           ← Lidl homepage deal scraper (~9 products)
│   └── lidl_flyers.py    ← Lidl flyer downloader (Playwright, retina, ~160pp)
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
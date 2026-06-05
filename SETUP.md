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

# Node.js + npm (for Svelte frontend build)
sudo pacman -S nodejs npm

# cloudflared (Cloudflare Tunnel client)
sudo pacman -S cloudflared
```

## 2. PostgreSQL Setup

```bash
sudo -u postgres initdb --locale=C.UTF-8 -D /var/lib/postgres/data
sudo systemctl enable --now postgresql
sudo -u postgres psql -c "CREATE USER misae WITH PASSWORD 'misae';"
sudo -u postgres psql -c "CREATE DATABASE misaevision OWNER misae;"
PGPASSWORD=misae psql -h localhost -U misae -d misaevision -f schema.sql
```

## 3. Python Virtual Environment

```bash
python3 -m venv venv
venv/bin/pip install psycopg2-binary requests uvicorn fastapi pillow

# Playwright (for Lidl flyers)
venv/bin/pip install playwright
venv/bin/python3 -m playwright install chromium
```

## 4. Run Scrapers

```bash
# Run once (all use requests, no browser needed)
venv/bin/python3 sources/mercadona.py      # ~4,403 products
venv/bin/python3 sources/alimerka.py --daily  # ~7,201 products
venv/bin/python3 sources/alcampo.py --daily   # ~14,286 products
venv/bin/python3 sources/bonpreu.py           # ~3,280 products
venv/bin/python3 sources/eroski.py            # ~4,113+ products (slow, checkpoint/resume)

# Runs that need Playwright (first time requires browser)
venv/bin/python3 sources/lidl.py             # 9 deals (homepage SSR)
venv/bin/python3 sources/lidl_flyers.py      # download flyer images
venv/bin/python3 sources/lidl_vision.py      # extract products via Qwen VL
venv/bin/python3 sources/aldi.py             # ~161 offers (4 date anchors)
venv/bin/python3 sources/gadisline.py        # ~12,020 products (Next.js + API)
venv/bin/python3 sources/familia.py          # ~785 categories (Tapestry, like Eroski)
```

### Eroski / Familia Online — checkpoint & logs

These scrapers save progress every category. If they crash mid-way, the next run resumes automatically:

- **Log file** (timestamped): `sources/{store}_scrape.log`
- **Checkpoint** (auto-resume): `sources/{store}_checkpoint.json`
- View live output via systemd: `journalctl --user -u eroski-scraper.service -f`
- Refresh category cache: `python3 sources/eroski.py --redownload-cache`

## 5. Frontend (Svelte 5 + Vite)

```bash
# Development (hot reload, proxy API to :8000)
cd frontend && npm run dev   # → http://localhost:5173

# Production build (output to frontend/static/)
cd frontend && npm run build
```

## 6. Run FastAPI Backend

```bash
# Development
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Production
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000
```

The API runs at `http://localhost:8000/api/*`. Swagger docs at `http://localhost:8000/docs`.
The frontend (if built) is served at `http://localhost:8000/`.

## 7. Public Access via Cloudflare Tunnel

```bash
# Quick Tunnel (development, URL changes each time)
cloudflared tunnel --url http://localhost:8000

# Persistent tunnel (requires domain, future)
cloudflared tunnel login
cloudflared tunnel create misaevision
cloudflared tunnel route dns misaevision midominio.xyz
cloudflared tunnel run misaevision
```

## 8. API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Server status |
| GET | `/api/supermarkets` | List supermarkets with data |
| GET | `/api/search?q=leche&limit=20` | Search products (optional `&supermarket=alimerka`) |
| GET | `/api/products/{id}` | Product detail + price history |

## 9. Daily Cron (Systemd Timers)

```bash
# Copy all service + timer files
cp systemd/*.service systemd/*.timer ~/.config/systemd/user/
systemctl --user daemon-reload

# Enable all timers
systemctl --user enable --now misaevision-mercadona.timer misaevision-alimerka.timer misaevision-lidl.timer misaevision-alcampo.timer misaevision-bonpreu.timer misaevision-aldi.timer misaevision-gadisline.timer misaevision-eroski.timer misaevision-familia.timer
```

| Timer | Time | Scraper |
|-------|------|---------|
| mercadona | 06:00 (randomized ±30min) | `sources/mercadona.py` |
| alimerka | 06:00 | `sources/alimerka.py --daily` |
| eroski | 05:30 | `sources/eroski.py` (checkpoint/resume) |
| familia | 05:45 | `sources/familia.py` (checkpoint/resume) |
| lidl | 06:15 | `sources/lidl.py + lidl_flyers.py + lidl_vision.py` |
| alcampo | 06:30 | `sources/alcampo.py --daily` |
| bonpreu | 06:45 | `sources/bonpreu.py` |
| aldi | 06:45 | `sources/aldi.py` |
| gadisline | 06:45 | `sources/gadisline.py` |

### Viewing scraper logs

All scrapers log to:
- **stdout** → captured by systemd journal: `journalctl --user -u misaevision-{name}.service -f`
- **Eroski/Familia only** → also write to `sources/{store}_scrape.log` (timestamped)

Check last run status:
```bash
systemctl --user list-timers  # next run time
systemctl --user status misaevision-eroski.service  # last run result
journalctl --user -u misaevision-alimerka.service --no-pager -n 20  # last 20 lines
```

## 10. File Structure

```
MisaeVision/
├── main.py                 ← FastAPI backend
├── schema.sql              ← PostgreSQL schema
├── sources/
│   ├── mercadona.py        ← Mercadona free API scraper (~4,403)
│   ├── alimerka.py         ← Alimerka Demandware (~7,201)
│   ├── alcampo.py          ← Alcampo SSR scraper (~14,286)
│   ├── bonpreu.py          ← Bon Preu Next.js SSR (~3,280)
│   ├── aldi.py             ← Aldi AEM + Playwright (~161)
│   ├── gadisline.py        ← Gadisline Next.js + catalog API (~12,020)
│   ├── eroski.py           ← Eroski Tapestry 5 SSR (checkpoint/resume)
│   ├── familia.py          ← Familia Online (thin wrapper around eroski.py)
│   ├── lidl.py             ← Lidl homepage deals (~9)
│   ├── lidl_flyers.py      ← Lidl flyer downloader (Playwright)
│   └── lidl_vision.py      ← Lidl flyer vision pipeline (Qwen VL)
├── frontend/
│   ├── src/
│   │   ├── App.svelte      ← Root component with router
│   │   ├── pages/          ← Search, ProductDetail, ShoppingList
│   │   ├── components/     ← NavBar, SearchBar, ProductCard
│   │   ├── stores.js       ← Svelte stores (cart, page)
│   │   ├── api.js          ← API client
│   │   └── app.css         ← Global styles
│   ├── static/             ← Built output (git ignored)
│   ├── vite.config.js
│   └── package.json
├── systemd/                ← Timer + service files
├── venv/                   ← Python venv (not committed)
├── AGENTS.md               ← AI agent instructions
├── ARCHITECTURE.md         ← System design
├── DECISIONS.md            ← Engineering decisions
├── HISTORY.md              ← Project narrative
├── TASKS.md                ← Active tasks
├── README.md               ← This file
└── SETUP.md                ← Complete setup guide
```

## 11. Troubleshooting

### PostgreSQL won't start
```bash
journalctl -u postgresql --no-pager -n 50
```

### Port 8000 already in use
```bash
lsof -i :8000
kill <PID>
```

### Scraper errors
- Check the journal for the specific scraper: `journalctl --user -u misaevision-{name}.service --no-pager -n 50`
- For Eroski/Familia: also check `sources/{store}_scrape.log`
- Most scrapers are idempotent — re-running them upserts existing products and skips duplicates
- Eroski/Familia save checkpoints, so a crashed run resumes from the last completed category

### Eroski/Familia are very slow
They have ~1500 categories to scan, most empty (parent cats). Each HTTP request has a 60s timeout with 3 retries. A full run takes 30-60 minutes. The checkpoint ensures it resumes where it left off if it crashes.
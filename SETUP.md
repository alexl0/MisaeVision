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
venv/bin/python3 sources/mercadona.py      # 4,323 products
venv/bin/python3 sources/alimerka.py --daily  # 7,349 products
venv/bin/python3 sources/alcampo.py --daily   # 10,859 products
venv/bin/python3 sources/lidl.py             # 9 deals (homepage)
venv/bin/python3 sources/lidl_flyers.py      # download flyer images
venv/bin/python3 sources/lidl_vision.py      # extract products via Qwen VL
```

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
cp systemd/*.service systemd/*.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now misaevision-mercadona.timer misaevision-alimerka.timer misaevision-lidl.timer misaevision-alcampo.timer
```

| Timer | Time | Scraper |
|-------|------|---------|
| mercadona | 06:00 | `sources/mercadona.py` |
| alimerka | 06:15 | `sources/alimerka.py --daily` |
| lidl | 06:15 | `sources/lidl.py + lidl_flyers.py + lidl_vision.py --model qwen/qwen3-vl-8b-instruct` |
| alcampo | 06:30 | `sources/alcampo.py --daily` |

## 10. File Structure

```
MisaeVision/
├── main.py                 ← FastAPI backend
├── schema.sql              ← PostgreSQL schema
├── sources/
│   ├── mercadona.py        ← Mercadona free API scraper (4,323)
│   ├── alimerka.py         ← Alimerka Demandware (7,349)
│   ├── alcampo.py          ← Alcampo SSR scraper (10,859)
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
See SETUP.md section 7.2 in the old version (scraper maintenance guide) or check the recovery notes in each scraper's docstring.
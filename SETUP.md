# Setup

Complete guide to set up and run MisaeVision on Arch Linux from scratch.

## 1. Prerequisites

```bash
# PostgreSQL 16+
sudo pacman -S postgresql

# Python 3.11+ (system) + pip
sudo pacman -S python python-pip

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

# Playwright (for Eroski/Familia category discovery, Lidl flyers)
venv/bin/pip install playwright
venv/bin/python3 -m playwright install chromium
```

## 4. Run Scrapers

Each scraper lives in its own subdirectory under `sources/`:

```bash
venv/bin/python3 sources/mercadona/scraper.py      # ~4,406 products
venv/bin/python3 sources/alimerka/scraper.py --daily  # ~7,238 products
venv/bin/python3 sources/alcampo/scraper.py --daily   # ~15,105 products
venv/bin/python3 sources/bonpreu/scraper.py           # ~3,280 products
venv/bin/python3 sources/eroski/scraper.py            # Eroski (checkpoint/resume)
venv/bin/python3 sources/familia/scraper.py           # Familia (checkpoint/resume)

# Scrapers that need Playwright:
venv/bin/python3 sources/lidl/scraper.py             # Lidl homepage deals
venv/bin/python3 sources/lidl/flyers.py              # Lidl flyer images
venv/bin/python3 sources/lidl/vision.py              # Lidl flyer OCR (Qwen VL)
venv/bin/python3 sources/aldi/scraper.py             # ~161 offers
venv/bin/python3 sources/gadisline/scraper.py        # ~12,020 products
venv/bin/python3 sources/masymas/scraper.py          # ~6,855 products
```

### Shared helpers

- `sources/category.py` — `ensure(conn, name, parent_id, supermarket)` — upsert categories into DB
- `sources/eroski_base.py` — shared scraping logic for Eroski and Familia (Apache Tapestry 5)

### Category filter (Eroski only)

Eroski scrapes ~1,500 category URLs. To skip non-grocery categories (electronics, furniture, etc.),
the scraper filters to 10 allowed top-level categories defined in `ALLOWED_TOP_CATEGORIES`:

```python
ALLOWED_TOP_CATEGORIES = {
    "alimentacion", "frescos", "higiene-y-belleza", "bebidas",
    "dulces-y-desayuno", "limpieza", "congelados",
    "bebe", "parafarmacia", "mascotas",
}
```

To clean up existing non-grocery products from the DB (one-time):

```bash
source venv/bin/activate
python3 sources/eroski_cleanup_nonfood.py
```

### Eroski / Familia — checkpoint & logs

These scrapers save progress every category. If they crash mid-way, the next run resumes automatically:

- **Log file**: `sources/eroski/eroski_scrape.log` (or `sources/familia/familia_scrape.log`)
- **Checkpoint**: `sources/eroski/eroski_checkpoint.json` (auto-resume)
- **Category cache**: `sources/eroski/eroski_categories.json` (discovered URLs, reusable)
- Refresh category cache: `venv/bin/python3 sources/eroski/scraper.py --redownload-cache`

## 5. Frontend (Svelte 5 + Vite)

```bash
# Development (hot reload, proxies /api to :8000)
cd frontend && npm run dev   # → http://localhost:5173

# Production build (output to frontend/static/)
cd frontend && npm run build
```

Note: `vite.config.js` has `emptyOutDir: true`, so each build wipes `frontend/static/`.
Static assets like images must be copied back after build:

```bash
cp logo/misae-sharingan-logo.jpg frontend/static/logo.jpg
cp logo/misae-sharingan-banda-ninja-supermercado.jpg frontend/static/banner.jpg
```

Images in `frontend/public/` are served by Vite dev server (localhost:5173) automatically.

## 6. Run FastAPI Backend

```bash
# Development (auto-reload)
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Production
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000
```

The API runs at `http://localhost:8000/api/*`. Swagger docs at `http://localhost:8000/docs`.
The frontend (if built) is served at `http://localhost:8000/`.

## 7. Public Access via Cloudflare Tunnel

### Quick Tunnel (development, URL changes each restart)

```bash
cloudflared tunnel --url http://localhost:8000
# → https://random-words.trycloudflare.com
```

### Persistent Tunnel (with domain)

```bash
# 1. Authenticate cloudflared (opens browser to Cloudflare)
cloudflared tunnel login

# 2. Create a named tunnel
cloudflared tunnel create misaevision
# → Tunnel ID: 5e8d0ef1-3487-43d8-8e42-4d6905cbdb83

# 3. Route the domain through the tunnel (adds DNS CNAME record in Cloudflare)
cloudflared tunnel route dns misaevision misaevision.com

# 4. Create config file ~/.cloudflared/config.yml:
cat > ~/.cloudflared/config.yml << 'EOF'
tunnel: 5e8d0ef1-3487-43d8-8e42-4d6905cbdb83
credentials-file: /home/al/.cloudflared/5e8d0ef1-3487-43d8-8e42-4d6905cbdb83.json

ingress:
  - hostname: misaevision.com
    service: http://localhost:8000
  - service: http_status:404
EOF

# 5. Run manually to test
cloudflared tunnel run misaevision

# 6. Install as systemd --user service (runs at login, survives terminal close, no sudo)
cp systemd/misaevision-cloudflared.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now misaevision-cloudflared
systemctl --user status misaevision-cloudflared

# Optional: keep running even when no one is logged in (for a headless server)
loginctl enable-linger al

# 7. To stop later:
systemctl --user stop misaevision-cloudflared
systemctl --user disable misaevision-cloudflared

# Comprobar
systemctl --user list-unit-files --type=service --state=enabled
```

### DNS propagation

After changing nameservers in Njalla to Cloudflare's, it can take 10 minutes to 2 hours for DNS to propagate globally. During this time `misaevision.com` may show "server not found" or the old Njalla page.

Check propagation status:
- Cloudflare dashboard: shows "Pending" → "Active" when nameservers are confirmed
- Terminal: `dig misaevision.com NS` should show Cloudflare's nameservers
- Tool: https://dnschecker.org

## 8. API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Server status |
| GET | `/api/supermarkets` | List supermarkets with data + product counts |
| GET | `/api/search?q=leche&limit=20` | Search products (optional `&supermarket=alimerka&category_id=<uuid>`) |
| GET | `/api/products/{id}` | Product detail + price history |
| GET | `/api/matchings` | Product matching groups (equivalent products across supermarkets) |
| GET | `/api/cart/optimize?ids=id1,id2&supermarkets=mercadona,alcampo` | Cheapest combination |
| GET | `/api/brands?q=danone` | Brand search |
| GET | `/api/stats` | Global + per-store statistics |

### Search parameters

| Param | Type | Description |
|-------|------|-------------|
| `q` | string | Search query (min 1 char) |
| `limit` | int | Results per page (default 20) |
| `offset` | int | Pagination offset |
| `supermarket` | string | Filter by supermarket (comma-separated) |
| `category_id` | UUID | Filter by category (from categories table) |
| `sort` | string | `name`, `price`, `unit_price`, `supermarket` |
| `order` | string | `asc` or `desc` |

## 9. Daily Scrapers (Systemd Timers)

```bash
# Copy all service + timer files
cp systemd/*.service systemd/*.timer ~/.config/systemd/user/
systemctl --user daemon-reload

# Enable all timers
systemctl --user enable --now misaevision-mercadona.timer misaevision-alimerka.timer \
  misaevision-lidl.timer misaevision-alcampo.timer misaevision-bonpreu.timer \
  misaevision-aldi.timer misaevision-gadisline.timer misaevision-eroski.timer \
  misaevision-familia.timer misaevision-masymas.timer
```

**After file reorganization (June 2026)**: if you updated systemd service files from git,
reload and re-enable:

```bash
cp systemd/*.service ~/.config/systemd/user/
systemctl --user daemon-reload
```

### Timer schedule

| Timer | Time | Scraper |
|-------|------|---------|
| mercadona | 06:00 (randomized ±30min) | `sources/mercadona/scraper.py` |
| alimerka | 06:15 | `sources/alimerka/scraper.py --daily` |
| lidl | 06:15 | `sources/lidl/scraper.py + flyers.py + vision.py` |
| alimerka (daily) | 06:15 | `sources/alimerka/scraper.py --daily` |
| eroski | 05:30 | `sources/eroski/scraper.py` |
| familia | 05:45 | `sources/familia/scraper.py` |
| alcampo | 06:30 | `sources/alcampo/scraper.py --daily` |
| bonpreu | 06:45 | `sources/bonpreu/scraper.py` |
| aldi | 06:45 | `sources/aldi/scraper.py` |
| gadisline | 06:45 | `sources/gadisline/scraper.py` |
| masymas | 06:00 | `sources/masymas/scraper.py` |

### Viewing scraper logs

```bash
# Via systemd journal (all scrapers)
journalctl --user -u misaevision-{name}.service -f

# Check last run status
systemctl --user list-timers                  # next run time
systemctl --user status misaevision-eroski.service  # last run result
journalctl --user -u misaevision-alimerka.service --no-pager -n 20

# Eroski/Familia also write to their own log files
tail -f sources/eroski/eroski_scrape.log
```

## 10. Database

### Categories system

Each scraper now populates the `categories` table with its own hierarchy:

| Supermarket | Hierarchy | Levels |
|-------------|-----------|--------|
| Mercadona | API: section → main category → subcategory | 3 |
| Alimerka | Numeric IDs (101 = parent of 10101) | 2 |
| Alcampo | Full SSR tree | N |
| Bon Preu | Full SSR tree | N |
| Eroski/Familia | URL path segments (frescos/frutas/naranjas) | N |
| Gadisline | 10 flat categories | 1 |
| Masymas | Path hierarchy (frescos/frutas-y-verduras) | 2 |
| Lidl/Aldi | Single-level per product | 1 |

Products have both `category_id` (FK → categories) and `category_name` (denormalized string).

### Backup

```bash
pg_dump -h localhost -U misae -d misaevision > misaevision_backup_$(date +%Y%m%d).sql
```

### Clean non-food Eroski products (run once after modifying categories)

```bash
source venv/bin/activate
python3 sources/eroski_cleanup_nonfood.py
```

## 11. File Structure (Dual Repo)

```
/home/al/Projects/MisaeVision-global/       ← aquí ejecutas opencode para todo
├── MisaeVision/                            ← PÚBLICO (codeberg.org/lokine/MisaeVision.git)
│   ├── main.py                             ← FastAPI backend
│   ├── schema.sql                          ← PostgreSQL schema
│   ├── sources → ../MisaeVision-scrapers   ← SYMLINK al repo privado
│   ├── frontend/
│   │   ├── src/{App, pages/, components/, ...}
│   │   ├── static/                         ← Built output (gitignored)
│   │   ├── vite.config.js
│   │   └── package.json
│   ├── systemd/                            ← Timer + service files
│   ├── venv/                               ← Python venv (gitignored)
│   ├── opencode.jsonc                      ← Modelo FREE
│   ├── AGENTS.md, ARCHITECTURE.md, ...
│   └── SETUP.md
│
├── MisaeVision-scrapers/                   ← PRIVADO (codeberg.org/lokine/MisaeVision-scrapers.git)
│   ├── mercadona/scraper.py
│   ├── alimerka/scraper.py
│   ├── ...
│   ├── lib/{category,unit_price}.py
│   ├── matcher/{matcher,llm,deepseek}.py
│   ├── GUIDE.md
│   └── opencode.jsonc                      ← Modelo de PAGO
│
└── opencode.jsonc                          ← Modelo PAGO (para ver ambos)
```

The `sources/` symlink lets `main.py` import scrapers seamlessly
(`sys.path.insert(0, 'sources')` works through the symlink).

## 12. Dual-Repo Workflow

### Why two repos?

| Repo | Visibility | Contains | AI Model |
|------|-----------|----------|---------|
| `MisaeVision` | **Público** (Codeberg) | App, frontend, docs, DB schema | FREE (`deepseek-v4-flash-free`) |
| `MisaeVision-scrapers` | **Privado** (Codeberg) | Scrapers, matchers, shared libs | PAGO (`deepseek-v4-flash`) |

Scrapers are private so supermarkets can't see how they work and block them.

### How to work

```bash
# Para trabajo PÚBLICO (app, frontend, docs) → modelo FREE
cd ~/Projects/MisaeVision-global/MisaeVision
opencode

# Para trabajo PRIVADO (scrapers) → modelo de PAGO
cd ~/Projects/MisaeVision-global/MisaeVision-scrapers
opencode

# Para trabajo en AMBOS → modelo de PAGO
cd ~/Projects/MisaeVision-global
opencode
```

### Git remotes

```bash
# Public repo
cd ~/Projects/MisaeVision
git remote -v
# → origin  git@codeberg.org:lokine/MisaeVision.git

# Private repo
cd ~/Projects/MisaeVision-scrapers
git remote -v
# → origin  git@codeberg.org:lokine/MisaeVision-scrapers.git
```

### SSH setup (one-time)

```bash
# Generar clave (si no tienes)
ssh-keygen -t ed25519 -C "codeberg"
cat ~/.ssh/id_ed25519.pub
# → Pega en Codeberg: Settings → SSH/GPG Keys → Add Key

# Cada vez que abras terminal (cachea passphrase 1 vez)
eval $(ssh-agent) && ssh-add ~/.ssh/id_ed25519
```

## 13. Git Repository (Legacy - pre-split)

Before June 2026, all code was in one repo. After the split:
- `MisaeVision` has sources/ removed from ALL git history via `git filter-repo`
- `MisaeVision-scrapers` has the full scraper history via `git subtree split`

### Push to both repos

```bash
eval $(ssh-agent) && ssh-add ~/.ssh/id_ed25519
cd ~/Projects/MisaeVision-global/MisaeVision && git push          # público
cd ~/Projects/MisaeVision-global/MisaeVision-scrapers && git push  # privado
```

## 14. Troubleshooting

### PostgreSQL won't start
```bash
journalctl -u postgresql --no-pager -n 50
```

### Port 8000 already in use
```bash
lsof -i :8000
kill <PID>
```

### Images disappear after frontend build
`vite.config.js` has `emptyOutDir: true`. Copy images back:

```bash
cp logo/*.jpg frontend/static/
```

### No images on Vite dev server (localhost:5173)
Copy to `frontend/public/`:

```bash
cp logo/*.jpg frontend/public/
```

### Scraper errors
```bash
journalctl --user -u misaevision-{name}.service --no-pager -n 50
# Eroski/Familia also write to their own log files
```

### Eroski is slow
~930 food categories (filtered from 1,531 total). Each category makes multiple HTTP requests with 60s timeout and 3 retries. The checkpoint ensures resume on crash.

### DNS not propagating
After changing nameservers on Njalla, it can take up to 2 hours.
Check: `dig misaevision.com NS` — should show Cloudflare's nameservers.
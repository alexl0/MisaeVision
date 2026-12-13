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
PGPASSWORD=misae psql -h localhost -U misae -d misaevision -f bd/schema.sql
```

## 2b. Entornos: producción vs desarrollo

Hay dos entornos en el mismo PC. **No tocan la misma base de datos.**

| | Producción | Desarrollo |
|---|---|---|
| BD | `misaevision` | `misaevision_dev` |
| API | uvicorn `:8000` | uvicorn `:8001` |
| Frontend | build estático servido por `:8000` | Vite `:5173` (proxy → `:8001`) |
| Público | `cloudflared` → `misaevision.com` | solo local |
| Scrapers | timer diario (escribe en prod) | manuales con `MISAE_DB_DSN=…dev` |

La base de datos se elige con la variable `MISAE_DB_DSN`; si no existe, se usa
producción (comportamiento previo):

```bash
# por defecto → producción
export MISAE_DB_DSN="host=localhost dbname=misaevision user=misae password=misae"
# desarrollo
export MISAE_DB_DSN="host=localhost dbname=misaevision_dev user=misae password=misae"
```

### Flujo de desarrollo

```bash
# 1. Copiar prod → dev (recrea misaevision_dev)
scripts/dev-db-refresh.sh

# 2. API dev en :8001 contra misaevision_dev (auto-reload)
scripts/dev-api.sh

# 3. Frontend dev (otra terminal) → proxy a :8001
scripts/dev-frontend.sh
# → http://localhost:5173
```

Producción sigue intacta en `:8000` + `misaevision.com`.

### Regla de migraciones
Aplicar **siempre primero en dev**, verificar, hacer backup de prod
(`pg_dump`), y solo entonces aplicar a producción.

## 3. Python Virtual Environment

```bash
python3 -m venv venv
venv/bin/pip install psycopg2-binary requests uvicorn fastapi pillow

# Playwright (for Eroski/Familia category discovery, Lidl flyers)
venv/bin/pip install playwright
venv/bin/python3 -m playwright install chromium
```

## 4. Run Scrapers (from private MisaeVision-scrapers repo)

Scrapers are in a separate private repo. Clone it:

```bash
git clone git@codeberg.org:lokine/MisaeVision-scrapers.git
```

Then run from the private repo root:

```bash
venv/bin/python3 mercadona/scraper.py      # ~4,406 products
venv/bin/python3 alimerka/scraper.py --daily  # ~7,238 products
venv/bin/python3 alcampo/scraper.py --daily   # ~15,105 products
venv/bin/python3 bonpreu/scraper.py           # ~3,280 products
venv/bin/python3 eroski/scraper.py            # Eroski (checkpoint/resume)
venv/bin/python3 familia/scraper.py           # Familia (checkpoint/resume)

# Scrapers that need Playwright:
venv/bin/python3 lidl/scraper.py             # Lidl homepage deals
venv/bin/python3 lidl/flyers.py              # Lidl flyer images
venv/bin/python3 lidl/vision.py              # Lidl flyer OCR (Qwen VL)
venv/bin/python3 aldi/scraper.py             # ~161 offers
venv/bin/python3 gadisline/scraper.py        # ~12,020 products
venv/bin/python3 masymas/scraper.py          # ~6,855 products
```

### Shared helpers (in private repo)

- `lib/category.py` — `ensure(conn, name, parent_id, supermarket)` — upsert categories into DB
- `lib/unit_price.py` — unified unit price parsing and normalization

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

### Eroski / Familia — checkpoint & logs (in private repo)

These scrapers save progress every category. If they crash mid-way, the next run resumes automatically:

- **Log file**: `eroski/eroski_scrape.log` (or `familia/familia_scrape.log`)
- **Checkpoint**: `eroski/eroski_checkpoint.json` (auto-resume)
- **Category cache**: `eroski/eroski_categories.json` (discovered URLs, reusable)
- Refresh category cache: `venv/bin/python3 eroski/scraper.py --redownload-cache`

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

# 6. Instalar los servicios (API + tunel) y activar linger
./scripts/install-services.sh

# Equivalente manual:
cp systemd/cloudflared.service systemd/misaevision-api.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now misaevision-api.service cloudflared.service
loginctl enable-linger "$USER"          # arrancar al encender sin iniciar sesion

# 7. Comprobar
systemctl --user status misaevision-api.service cloudflared.service
cloudflared tunnel list                 # CONNECTIONS no debe estar vacio
curl -s -o /dev/null -w "%{http_code}\n" https://misaevision.com/api/health
```

### Error 1033 (`Cloudflare Tunnel error`)

Significa que Cloudflare no ve **ninguna** conexión del túnel con nombre. No es
el dominio. Comprueba en este orden:

```bash
cloudflared tunnel list        # si CONNECTIONS esta vacio, el tunel no corre
systemctl --user status cloudflared.service
journalctl --user -u cloudflared -n 50 --no-pager
systemctl --user restart cloudflared.service
```

Causa habitual: haber arrancado `cloudflared tunnel --url ...` (quick tunnel,
URL aleatoria de trycloudflare.com) en vez del túnel con nombre.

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

## 9. Daily Scrapers — Systemd Timer

A single systemd `--user` timer runs `run_all.py` daily, which launches all scrapers in parallel.

This runs as your user (no root needed), so Playwright browsers in your home directory work correctly.

### Install

```bash
bash systemd/install.sh
systemctl --user daemon-reload
systemctl --user enable --now misaevision-daily.timer
```

The timer triggers once per day with a random delay of up to 30 minutes (see `systemd/misaevision-daily.timer`).

### Check status

```bash
systemctl --user list-timers | grep misaevision      # next run
journalctl --user -u misaevision-daily.service -n 30  # last run output
journalctl --user -u misaevision-daily.service -f     # follow live
```

### Manual execution

```bash
cd ~/Projects/MisaeVision-global/MisaeVision
venv/bin/python3 run_all.py                    # default: 2 at a time
venv/bin/python3 run_all.py --all              # all at once
venv/bin/python3 run_all.py --only mercadona   # specific scrapers
venv/bin/python3 run_all.py --skip aldi        # exclude some
venv/bin/python3 run_all.py --dry-run          # preview only
```

### Logs

`run_all.py` writes structured logs to `logs/YYYY-MM-DD/NAME.log` plus `logs/YYYY-MM-DD/summary.json` with per-scraper status.

### If you move the repo

Run `bash systemd/install.sh` again to regenerate the service file with the new paths.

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

### Clean non-food Eroski products (run once from private repo)

```bash
cd /path/to/MisaeVision-scrapers
source ../MisaeVision/venv/bin/activate
python3 eroski/cleanup_nonfood.py
```

## 11. File Structure (Dual Repo)

```
/home/al/Projects/MisaeVision-global/       ← aquí ejecutas opencode para todo
├── MisaeVision/                            ← PÚBLICO (codeberg.org/lokine/MisaeVision.git)
│   ├── main.py                             ← FastAPI backend (solo lee BD)
│   ├── schema.sql                          ← PostgreSQL schema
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

The `sources/` dir is NOT in the public repo. Scrapers run independently from
`MisaeVision-scrapers/`. The API only reads the database — no runtime dependency
on scraper code.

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

## 10. Reinstalar en otro PC (checklist)

### Lo que está en git (no hay que copiar a mano)

- Código de la app, frontend, scrapers, migraciones, scripts, `systemd/*.service`.
- Documentación (`README`, `SETUP`, `ARCHITECTURE`, `DECISIONS`).

### Lo que NO está en git (secretos y datos) — hay que respaldarlo aparte

| Qué | Dónde | Cómo recuperarlo |
|---|---|---|
| Credenciales del túnel | `~/.cloudflared/` (`cert.pem`, `<tunnel-id>.json`, `config.yml`) | Copia de seguridad **cifrada**; o `cloudflared tunnel login` + `cloudflared tunnel create misaevision` + `cloudflared tunnel route dns` (el ID cambiará: actualiza `config.yml`) |
| Claves de IA | `~/.config/misaevision/env` | Volver a generarlas en OpenCode/OpenRouter |
| Base de datos | `~/misaevision-backups/*.dump` | `pg_restore` (ver abajo) |
| Flyers de Lidl | `~/.local/share/misaevision/flyers/` | Se descargan solos en la siguiente run |

> `~/.cloudflared/` es la llave del dominio: si se pierde y no hay copia, hay que
> crear un túnel nuevo y cambiar el CNAME de `misaevision.com` en Cloudflare.
> Guárdalo cifrado (por ejemplo en un USB o en un gestor de contraseñas).

### Pasos

```bash
# 1. Repos (el worktree dev no hace falta en otra maquina)
git clone git@codeberg.org:lokine/MisaeVision.git        # o el remoto github
git clone git@codeberg.org:lokine/MisaeVision-scrapers.git

# 2. Entorno Python y Playwright
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
playwright install chromium

# 3. Frontend
cd frontend && npm install && npm run build && cd ..

# 4. Base de datos
createdb -h localhost -U misae misaevision
pg_restore -h localhost -U misae -d misaevision --no-owner ~/misaevision-backups/<ultimo>.dump

# 5. Secretos
install -d -m 700 ~/.config/misaevision
$EDITOR ~/.config/misaevision/env          # claves LLM (ver abajo)
cp -r <copia-segura>/cloudflared ~/.cloudflared && chmod 700 ~/.cloudflared

# 6. Servicios y timers
./scripts/install-services.sh
cp systemd/misaevision-*.service systemd/misaevision-*.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now misaevision-daily.timer misaevision-backup.timer \
  misaevision-offers.timer misaevision-matcher.timer

# 7. Comprobar
curl -s https://misaevision.com/api/health
python3 scripts/daily-report.py
```

### Variables del archivo `~/.config/misaevision/env`

```
PGPASSWORD=...
OPENAI_API_BASE=...
OPENAI_API_KEY=...
MISAE_LLM_BASE=...
MISAE_LLM_KEY=...
MISAE_LLM_SESSION=...
MISAE_MATCH_MODEL=glm-5.3-flash
MISAE_VISION_BASE=...
MISAE_VISION_KEY=...
MISAE_VISION_MODEL=qwen3.8-flash
```

### Ritmo de trabajo con dos worktrees

`MisaeVision/` (main, producción) y `MisaeVision-dev/` (rama
`feature/price-history`, pruebas) **son el mismo repositorio**: los commits van
al mismo `.git`. Para respaldar todo, sube ambas ramas a los dos remotos:

```bash
cd MisaeVision
git push origin main feature/price-history      # Codeberg
git push github main feature/price-history      # GitHub
```

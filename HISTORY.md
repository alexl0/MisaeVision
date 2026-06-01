# Project History

## 2026-05-22: Bootstrap
- Created repo with doc skeleton. Installed opencode, bun, GStack, Playwright.

## 2026-05-23: Tooling + provider
- Configured GStack. Caveman REJECTED (incompatible). Crypto payment flow verified.

## 2026-05-24: Research phase
- Surveyed all OS supermarket projects. Found Mercadona's public API.
- Tested mariodi84 RapidAPI: 5 supers, 32k products, all endpoints working.
- Created REFERENCE.md catalog.

## 2026-05-26: Pre-implementation decisions
- Stack: Python + FastAPI + PostgreSQL + Cloudflare Tunnel.
- No user images (EU DSA liability). Stop researching, start building.

## 2026-05-27: Implementation start
- schema.sql created and applied. Mercadona scraper working (4,355 products).
- FastAPI backend with search/product detail/supermarket endpoints.
- SETUP.md created.

## 2026-05-27: Alimerka scraper + DB seeded
- Alimerka scraper using gstack Chromium for guest login. 7,345 products.
- DB: 11,700 products total.

## 2026-05-28: Automated login + daily cron + investigations
- Alimerka auto-login (no Chromium needed). Systemd timer at 06:00.
- Carrefour: identified EmpathyX + Cloudflare Turnstile — BLOCKED.
- Dia: Akamai Bot Manager — BLOCKED.
- Lidl: homepage scraper (~9 products), MyraCloud CDN.
- Alcampo: AWS CloudFront, SSR viable.
- Product matching strategy documented.

## 2026-05-29: Alcampo working + all systemd timers
- Alcampo scraper: 10,859 products from 344 categories via `__INITIAL_STATE__` SSR.
- All 4 systemd timers installed (mercadona 06:00, alimerka 06:15, lidl 06:15, alcampo 06:30).
- SETUP.md expanded with Playwright guide + scraper maintenance.
- Lidl flyer downloader: Playwright, 2400px retina, 160 pages.

## 2026-06-01: Frontend + vision pipeline + deployment

### Frontend (Svelte 5 + Vite)
- Decision: no Flutter, no app stores, no Google dependencies.
- Created `frontend/` with Vite + Svelte 5 template.
- Pages: Search (debounced), ProductDetail (price history), ShoppingList (cart with +/-).
- Components: NavBar (sticky, cart counter), SearchBar, ProductCard.
- Stores: `page` (router), `cart` (add/remove/quantity/total).
- Build output: 47KB JS + 4.7KB CSS → `frontend/static/`.

### Backend restructuring
- API endpoints moved under `/api/` prefix.
- FastAPI serves frontend static files for all other routes.
- CORS open.

### Lidl flyers: real images
- Switched from Playwright screenshots to real imgproxy JPEG download.
- 20× smaller files. Better OCR quality.

### Lidl vision pipeline
- First run: 615 products from 3 flyers, $0.033 total.
- Default model: Qwen VL 8B (open source, Apache 2.0).
- Cost: ~$0.06/month for weekly flyers.

### Infrastructure
- `cloudflared` installed (Apache 2.0, from Arch repos).
- Quick Tunnel working: `cloudflared tunnel --url http://localhost:8000`.

### Provider fix
- Removed `:DeepInfra` suffix from opencode.jsonc (was causing 502 timeouts on long responses).

### DB totals
- 23,233 products, 62,363 prices, 11,824 promotions.
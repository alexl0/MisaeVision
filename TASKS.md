# Tasks

## Active

- [x] Database schema designed (schema.sql) — 5 tables
- [x] PostgreSQL installed and configured
- [x] Schema applied to DB
- [x] Mercadona API data source (sources/mercadona.py) — 4,323 products
- [x] Alimerka scraper (sources/alimerka.py) — 7,349 products, auto-login
- [x] Alcampo scraper (sources/alcampo.py) — 10,859 products, SSR
- [x] Lidl scraper (sources/lidl.py) — 9 products from homepage SSR
- [x] Lidl flyer downloader (sources/lidl_flyers.py) — real imgproxy JPEG, 2400px
- [x] Lidl vision pipeline (sources/lidl_vision.py) — Qwen VL 8B, 615 products, $0.033
- [x] FastAPI backend (main.py) — search, product detail, supermarkets, health
- [x] All endpoints under `/api/` prefix
- [x] FastAPI serves frontend static files
- [x] Systemd timers for all 4 scrapers (06:00-06:30)
- [x] Svelte 5 + Vite frontend (frontend/) — Search, ProductDetail, ShoppingList
- [x] cloudflared installed and tested
- [x] All documentation updated (AGENTS, ARCHITECTURE, DECISIONS, HISTORY, README, SETUP)

## In Progress

- [ ] PWA manifest + service worker (offline cache)
- [ ] Endpoint /api/cart/optimize (cheapest combination across supermarkets)
- [ ] Product matching table (LLM groups equivalent products)
- [ ] Filter by supermarket in Search UI
- [ ] Price history chart in ProductDetail
- [ ] Njalla .xyz domain (when ready for permanent URL)

## Backlog

- [ ] Cloudflare persistent tunnel (configured domain instead of Quick Tunnel)
- [ ] Flutter mobile app (only if web proves insufficient)
- [ ] User-contributed prices with trust scores
- [ ] Pluggable scraper adapter interface (community contributions)
- [ ] Carrefour scraper (B2B API key or Cloudflare bypass)
- [ ] Dia scraper (Akamai Bot Manager bypass)
- [ ] Condis scraper (investigation needed)

## Known Issues

- DeepInfra provider timed out on long responses → removed `:DeepInfra` suffix, OpenRouter routes automatically now
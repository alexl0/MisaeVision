# Tasks

## Active

- [x] Database schema designed (schema.sql) — 5 tables (stores, categories, products, prices, users)
- [x] PostgreSQL installed and configured
- [x] Schema applied to DB
- [x] Mercadona API data source written (sources/mercadona.py) — free, unlimited, 0 dependencies
- [x] FastAPI backend written and tested (main.py) — search, product detail, supermarkets, health
- [x] Mercadona source run — 4355 products in DB
- [x] Alimerka scraper written (sources/alimerka.py) — 7345 products in DB (27 categories + offers)
- [x] uvicorn installed, FastAPI tested
- [x] Set up daily cron for price updates (systemd timer @ 6AM)
- [x] Lidl scraper written (sources/lidl.py) — 9 products from homepage SSR
- [x] Systemd timer for Lidl @ 06:15
- [x] Lidl flyer scraper (sources/lidl_flyers.py) — Playwright, 2400px, skips seen flyers
- [x] Alcampo scraper (sources/alcampo.py) — SSR from __INITIAL_STATE__, 50 products/category
- [ ] Cloudflare Tunnel for public HTTPS access

## Backlog

- Dia scraper (Akamai Bot Manager — likely headed Chromium needed)
- Alcampo scraper (SSR with __INITIAL_STATE__, viable but complex)
- Carrefour scraper (Cloudflare Turnstile — B2B API key needed)
- Product matching/normalization across supermarkets
- PWA frontend
- Flutter mobile app
- F-Droid publishing
- iOS App Store research

## Done

- Full research: OS projects, commercial alternatives, APIs (REFERENCE.md)
- Stack decisions (Python, FastAPI, PostgreSQL, Cloudflare Tunnel, PWA)
- No user images decision (EU DSA liability)
- OpenFoodFacts ecosystem evaluated
- Schema with source tracking + conflict resolution
- Mercadona free API client working (product detail, categories, prices, barcodes, promotions)
- FastAPI backend with search + product detail + supermarket listing
- Alimerka scraper (all categories + offers, promo detection + normalization, auto-login)
- 11,700 total products in DB (4,355 Mercadona + 7,345 Alimerka)
- uvicorn + FastAPI verified working
- SETUP.md created
- Per-supermarket scrapeability map (BLOCKED/VIABLE/LIMITED)
- Lidl scraper (homepage deals only, ~9 products)
- Lidl flyer downloader (Playwright, retina screenshots, 160 pages, 503MB downloaded)
- Alcampo scraper (SSR-based, 50 products per category, productEntities extraction)
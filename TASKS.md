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
- [ ] Cloudflare Tunnel for public HTTPS access

## Backlog

- Carrefour/Dia/Alcampo scrapers
- Product matching/normalization across supermarkets (LLM on-device?)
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
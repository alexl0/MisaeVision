# Tasks

## Active

- [x] Database schema designed (schema.sql) — 5 tables (stores, categories, products, prices, users)
- [x] PostgreSQL installed and configured
- [x] Schema applied to DB
- [x] Mercadona API data source written (sources/mercadona.py) — free, unlimited, 0 dependencies
- [x] FastAPI backend written (main.py) — search, product detail, supermarkets endpoints
- [ ] Run Mercadona source to seed data (~25 min)
- [ ] Install uvicorn, test FastAPI
- [ ] Write Alimerka scraper (Asturias)
- [ ] Set up daily cron for price updates
- [ ] Cloudflare Tunnel for public HTTPS access

## Backlog

- Carrefour/Dia/Alcampo scrapers
- PWA frontend
- Flutter mobile app
- Product matching via Open Food Facts barcode API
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
- SETUP.md created
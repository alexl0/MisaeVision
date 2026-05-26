# Tasks

## Active

- [x] Database schema designed (schema.sql) — 5 tables (stores, categories, products, prices, users)
- [ ] Set up PostgreSQL on local PC and apply schema
- [ ] Write Python ingest script (RapidAPI → PostgreSQL, paginated, rate-limited)
- [ ] Seed database with first product batch
- [ ] Build FastAPI endpoint: GET /search?q=leche
- [ ] Set up daily cron for price updates
- [ ] Cloudflare Tunnel for public HTTPS access

## In progress

- Source data evaluation complete. Decision: RapidAPI primary, Mercadona direct API fallback, OpenFoodFacts Open Prices for user-contributed data.

## Backlog

- Alimerka scraper (Asturias)
- Flutter mobile app (after PWA proves concept)
- Product matching via Open Food Facts barcode API
- i18n support
- F-Droid publishing
- iOS App Store research

## Done

- Full research: OS projects, commercial alternatives, APIs (REFERENCE.md)
- Stack decisions (Python, FastAPI, PostgreSQL, Cloudflare Tunnel, PWA)
- No user images decision (EU DSA liability)
- OpenFoodFacts ecosystem evaluated (Open Prices for contributions, barcode DB for matching)
- Schema designed with source tracking + conflict resolution
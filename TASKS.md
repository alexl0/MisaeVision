# Tasks

## MVP: Backend pipeline

- [ ] Set up PostgreSQL on local PC
- [ ] Create database schema (products, prices, stores, categories)
- [ ] Write ingest script: pull from RapidAPI → normalize → insert into DB
- [ ] Set up daily cron for price updates
- [ ] Build FastAPI REST endpoints (search, compare, price history)
- [ ] Test API with curl/browser
- [ ] Set up Cloudflare Tunnel for public HTTPS access
- [ ] Monitor API usage (20 req/hr limit on BASIC plan)

## MVP: Frontend (PWA)

- [ ] Design minimal PWA UI (search, product list, price comparison)
- [ ] Build search interface
- [ ] Build price comparison page (per-store, per-date)
- [ ] Build shopping list with basket optimizer
- [ ] Add offline caching

## Infrastructure

- [ ] Install & configure Cloudflare Tunnel
- [ ] Set up systemd services (FastAPI, cron)
- [ ] Create backup strategy for Postgres (5TB HDD available)
- [ ] Monitor disk usage for price history growth

## Future

- [ ] Build own scrapers for supermarkets not in RapidAPI (Alimerka, local shops)
- [ ] Scraper adapter interface (pluggable modules for community)
- [ ] Flutter mobile app (F-Droid + Play Store)
- [ ] User-contributed prices with trust scores
- [ ] iOS App Store deployment (research requirements)
- [ ] i18n support
- [ ] Reproducible builds
- [ ] Migration plan from PC to VPS when scaling

## Done

- Initial repo setup with doc structure
- OpenCode + GStack + Playwright installed
- bun installed
- Provider research + crypto payment verified
- Full research phase: all OS projects, commercial alternatives, APIs documented
- REFERENCE.md created
- Stack decisions made (Python, FastAPI, PostgreSQL, PWA, Cloudflare Tunnel)
- Architecture documented
- Documentation consolidated (no duplicates)

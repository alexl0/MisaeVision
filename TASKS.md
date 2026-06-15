# Tasks

## Active

- [x] Database schema designed (schema.sql) — 5 tables
- [x] PostgreSQL installed and configured
- [x] Schema applied to DB
- [x] Mercadona API data source (private repo: MisaeVision-scrapers)mercadona.py) — 4,403 products
- [x] Alimerka scraper (private repo: MisaeVision-scrapers)alimerka.py) — 7,201 products, auto-login
- [x] Alcampo scraper (private repo: MisaeVision-scrapers)alcampo.py) — 14,286 products, SSR
- [x] Lidl scraper (private repo: MisaeVision-scrapers)lidl.py) — 9 products from homepage SSR
- [x] Lidl flyer downloader (private repo: MisaeVision-scrapers)lidl_flyers.py) — real imgproxy JPEG, 2400px
- [x] Lidl vision pipeline (private repo: MisaeVision-scrapers)lidl_vision.py) — Qwen VL 8B, 615 products, $0.033
- [x] FastAPI backend (main.py) — search, product detail, supermarkets, health, matchings, cart/optimize, brands
- [x] All endpoints under `/api/` prefix
- [x] FastAPI serves frontend static files
- [x] Systemd timers for all 6 scrapers (06:00-06:45)
- [x] Svelte 5 + Vite frontend (frontend/) — Search, ProductDetail, ShoppingList, Matchings, Home
- [x] cloudflared installed and tested
- [x] All documentation updated (AGENTS, ARCHITECTURE, DECISIONS, HISTORY, README, SETUP)
- [x] Bon Preu / Esclat scraper (private repo: MisaeVision-scrapers)bonpreu.py) — Next.js SSR, 3,280 products, Catalan
- [x] Aldi offers scraper (private repo: MisaeVision-scrapers)aldi.py) — AEM + Playwright, 4 date anchors, 161 products
- [x] Product matching pipeline (private repo: MisaeVision-scrapers)matcher_deepseek.py) — DeepSeek groups equivalent products
- [x] Shopping list optimizer (/api/cart/optimize) — cheapest combination across supermarkets
- [x] Matchings frontend page — accordion expand/collapse, thumbnails
- [x] Home page with 3 navigation cards (Buscar, Cesta, Agrupaciones)
- [x] Thumbnails in matchings and product alternatives (36x36px)
- [x] Brand-aware product fingerprinting in matcher
- [x] Query persistence when navigating back from product detail
- [x] Aldi brand extraction from `.mod-article-tile__brand`
- [x] Aldi thumbnail URLs with `https://www.aldi.es` prefix
- [x] Aldi source_url unique per product (from `.mod-article-tile__action` href)
- [x] Gadisline scraper (private repo: MisaeVision-scrapers)gadisline.py) — Next.js + catalog API, Playwright for auth, 12,020 products
- [x] Eroski scraper (private repo: MisaeVision-scrapers)eroski.py) — Apache Tapestry 5, SSR products, pagination, DB upsert
- [x] Familia Online scraper (private repo: MisaeVision-scrapers)familia.py) — thin wrapper around eroski.py, different BASE

## In Progress

- [ ] Eroski scraper: full run (~1531 categories, currently running via systemd)
- [ ] Familia Online scraper: full run (~785 categories, currently running via systemd)
- [ ] Fresh scrape (all scrapers after unit_price fixes to repopulate DB)
- [ ] PWA manifest + service worker (offline cache)
- [ ] Filter by supermarket in Search UI
- [ ] Price history chart in ProductDetail
- [ ] Njalla .xyz domain (when ready for permanent URL)
- [ ] Re-run matcher with brand-including fingerprints (594 candidates)

## Done

- [x] Shared unit_price module (`unit_price.py` in private repo) — unified parsing, normalization, and label detection for all scrapers
- [x] Refactored Alimerka, Eroski, Aldi, Masymas to remove duplicated `extract_unit_price_from_name()`
- [x] Fixed Eroski `parse_unit_price` bug (`.replace(".", "")` destroyed decimal numbers like "1.50€" → 150.0)
- [x] Fixed Bon Preu /100g normalization (multiply by 10 for €/kg, €/l)
- [x] Fixed Lidl unit_price (was copying raw price, now uses name-based fallback)
- [x] Added unit labels (`products.unit`) to Alcampo, Gadisline, Lidl
- [x] Updated `backfill_unit_price.py` to import from shared module
- [x] Created `GUIDE.md in private repo` — scraper best practices, anti-patterns, platform guide

## Backlog

- [ ] Cloudflare persistent tunnel (configured domain instead of Quick Tunnel)
- [ ] Flutter mobile app (only if web proves insufficient)
- [ ] User-contributed prices with trust scores
- [ ] Pluggable scraper adapter interface (community contributions)
- [ ] Carrefour scraper (B2B API key or Cloudflare bypass)
- [ ] Dia scraper (Akamai Bot Manager bypass)
- [ ] Condis scraper (investigation needed)
- [ ] Lidl vision resumption (recharge credits, 402 Payment Required)
- [ ] Systemd timers for Eroski and Familia Online scrapers
- [ ] Update ARCHITECTURE.md with Eroski/Familia platform details

## Known Issues

- DeepInfra provider timed out on long responses → removed `:DeepInfra` suffix, OpenRouter routes automatically now
- Lidl vision: 402 Payment Required on flyer page (credits exhausted). Checkpoint tracks progress.
- Aldi: offers only (~161 products), no full catalogue available
- Bon Preu: Catalan only (CA-ES), no Spanish translation
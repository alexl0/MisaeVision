# Project History

## 2026-05-22: Bootstrap
- Created repo with doc skeleton. Installed opencode, bun, GStack, Playwright.

## 2026-05-23: Tooling + provider
- Configured GStack. Caveman REJECTED (incompatible). Crypto payment flow verified (XMR→USDC→OpenRouter).

## 2026-05-24: Research phase
- Surveyed all OS supermarket projects (mercapy, mercaapi, ratoneando-go, preciazo, etc.)
- Found Mercadona's public API (tienda.mercadona.es, Algolia, per-warehouse pricing)
- Commercial alternatives: soysuper, pepesto
- Tested mariodi84 RapidAPI: 5 supers, 32k products, all endpoints working
- Created REFERENCE.md catalog

## 2026-05-26: Pre-implementation decisions
- Stack: Python + FastAPI + PostgreSQL + Cloudflare Tunnel
- MVP: RapidAPI → our DB → our API → PWA frontend
- No user images (EU DSA liability)
- Source priority system (direct API > RapidAPI > scrapers > user)
- OpenFoodFacts Open Prices discovered: handles user price contributions, moderation, legal
- Decision: stop researching, start building

## 2026-05-27: Implementation start
- schema.sql created and applied (5 tables, source tracking, unique constraints)
- ingest.py written: pulls 32k products from mariodi84 RapidAPI into DB (73 requests, ~3.5h)
- fetch_prices.py written but `/compare` endpoint returns null prices for non-Mercadona products
- Mercadona free API client (sources/mercadona.py): connects to tienda.mercadona.es public API
- Mercadona API verified: categories (151), subcategories with products, product details with price/barcode/thumbnail/promotion info
- FastAPI backend (main.py): /search, /products/{id}, /supermarkets, /health endpoints
- SETUP.md created for new developers
- Decision: build own scrapers for Carrefour/Dia/Alcampo instead of depending on paid RapidAPI

## 2026-05-27: Alimerka scraper + DB seeded
- Alimerka scraper (sources/alimerka.py) using `browse` (gstack Chromium) for guest login (CP 33400)
- Session cookies extracted from browse, reused via Python `requests` for AJAX `Search-UpdateGrid` calls
- 1320 Alimerka offers scraped (55 of 63 pages, 24 products/page)
- DB had 5673 products (4355 Mercadona + 1318 Alimerka)

## 2026-05-27 (late): Full Alimerka categories + promos + FASTAPI test
- **scraper rewrite**: captures promo types (2x1, 2ª UD 50%, 3x2, etc.) via `tile-promotions` HTML + price discounts
- **promo normalization**: maps raw promo text to normalized keys (e.g. "2ª UD 50%" → "2nd_unit_50") for cross-supermarket search
- **all 14 categories scraped**: 7,345 Alimerka products with prices and promotions
- **DB total**: 11,700 products (4,355 Mercadona + 7,345 Alimerka)
- **6,511 real promos** detected
- FastAPI tested with uvicorn: /search, /products/{id}, /supermarkets, /health all working
- opencode.jsonc: added `"lsp": true`

## 2026-05-28: Automated login + daily cron
- **Auto-login**: scraper now calls `Stores-FindByZipcode` directly — no Chromium needed. Login is fully automated.
- **CLI flags**: `--daily` (clean + all cats), `--all`, `--category`, `--clean`
- **Systemd timer**: `misaevision-alimerka.timer` runs daily at 6:00 AM
- **Scraper complete**: all 27 subcategories + offers, auto-login, cron-ready

## 2026-05-28 (late): Carrefour investigation + product matching strategy
- **Carrefour platform identified**: NOT VTEX — uses **EmpathyX** search SaaS with Cloudflare Turnstile protection
- Cloudflare blocks all non-browser access (curl 403, headless browser 403, only headed Chromium bypasses CAPTCHA)
- Carrefour scraper deferred until Cloudflare bypass solution is found (API key or session persistence)
- **Product matching strategy** documented in DECISIONS.md: a `matchings` table updated weekly by server-side LLM, grouping equivalent products across supermarkets with €/kg normalization
- DB final: 11,672 products (4,323 Mercadona + 7,349 Alimerka), 8,050 real promos
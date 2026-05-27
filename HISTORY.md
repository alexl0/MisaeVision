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
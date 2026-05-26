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
- OpenFoodFacts Open Prices discovered: handles user price contributions, moderation, legal. We consume their API instead of building our own.
- Open Food Facts product database (4.5M products, barcodes) useful for product matching
- Decision: stop researching, start building
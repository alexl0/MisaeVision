# Project History

## 2026-05-22: Bootstrap
- Created MisaeVision repo with documentation skeleton (CONTEXT.md, ARCHITECTURE.md, AGENTS.md, DECISIONS.md, HISTORY.md, README.md, TASKS.md)
- Installed opencode, bun, GStack (53 skills), Playwright Chromium

## 2026-05-23: Tooling + provider
- Configured GStack skills in opencode
- Tried Caveman install → REJECTED (incompatible format)
- Researched AI providers + crypto payment: XMR → Trocador → USDC Polygon → OpenRouter

## 2026-05-24: Research phase (day 1)
- Investigated all open-source supermarket price projects (mercapy, mercaapi, ratoneando-go, preciazo, cooko, supermarketComparator, etc.)
- Found Mercadona's public API (tienda.mercadona.es, Algolia, per-warehouse pricing)
- Identified commercial alternatives (soysuper, pepesto, mariodi84 RapidAPI)
- Decisions: global pluggable-scraper architecture, community-driven, privacy-first
- Created REFERENCE.md as comprehensive catalog

## 2026-05-24 (evening): API testing
- Tested mariodi84 RapidAPI live — all endpoints working
- Discovered 12 Mercadona regional warehouses
- Investigated Actowiz Solutions → enterprise-only, not useful
- Documented API data formats in REFERENCE.md

## 2026-05-26: Pre-implementation decisions
- Finalized stack: Python + FastAPI + PostgreSQL + Cloudflare Tunnel
- MVP scope: RapidAPI → our DB → our API → PWA frontend
- Deferred: scraper adapter interface, community features, user-uploaded images
- Decision: no user images (EU DSA liability). Ship first, generalize later.
- Consolidated .md files: removed duplicates, each file has single purpose

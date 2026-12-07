# Architecture

## Project Vision

Open-source supermarket price comparison app. User enters a shopping list, app finds the cheapest combination across supermarkets considering current prices and promotions. Community-driven: anyone can contribute scrapers for their local supermarkets.

## System Overview (MVP, June 2026)

```
                         cloudflared tunnel
                              │
                       FastAPI :8000
                       ├── /api/* → REST API
                       │   └── /api/matchings, /api/cart/optimize
                       └── /* → frontend/static/ (Svelte SPA)
                              │
                        PostgreSQL :5432
                    42,678 products, 79,869 prices
                              │
        ┌──────┬──────┬──────┬──────┬──────┬──────┬──────┐
        │      │      │      │      │      │      │      │
   Mercadona Alimerka Alcampo  Lidl  BonPreu  Aldi Gadisline
   (Algolia)(Demand) (SSR)  (flyer  (Next.js (AEM   (Next.js
    free     auto   INITIAL  +vision SSR,    Playwr. catalog
     API    login)  STATE)  QwenVL)  INITIAL 4 dates  API)
                                   STATE)     161 prods 12k prods
```

## Stack Decisions

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Backend | Python + FastAPI | User knows Python. All scrapers are Python. FastAPI auto-generates Swagger docs. Async. |
| Database | PostgreSQL | Concurrent writes from scrapers. JSON columns flexible. Standard, boring, proven. |
| Frontend | Svelte 5 + Vite | MIT license. Compiles to vanilla JS (no runtime). No Google/Facebook vendor lock. SPA served as static files. |
| Infra | PC local + Cloudflare Tunnel | Core Ultra 7 + 32GB RAM beats any €5 VPS. Tunnel gives HTTPS without fixed IP. Free (Apache 2.0 client). |
| Images | API thumbnails only | No user uploads (legal/moderation liability). Thumbnails negligible size. |

## Data Model (current)

- **Product**: id (UUID), name, category_id, category_name, brand, unit, thumbnail_url, source, external_id, **is_food** (clasificador por palabras)
- **Price**: product_id, store_id, price, unit_price, captured_at, is_promotion, promotion_details, source_trust
- **Store**: id, name, chain, country, region, source_priority
- **Category**: id, name, parent_id, supermarket (per-supermarket hierarchies)
- **User**: id, identity_hash, trust_score (not yet used in MVP)

## Offers & data quality

- `product_offers` (materialized view): current price vs `old_price` and vs the
  90-day median. `old_price` only counts when it is not inflated (>1.2× median).
  Min 8 % discount / 0.20 € saving, cap 85 %. Refreshed after each scrape run
  (daily timer 03:30 too).
- `products.is_food` marks non-food (electronics, cosmetics, cleaning…). Non-food
  is sorted last by €/kg and its €/kg is hidden in the UI; offers default to food.
- `scripts/quality_report.py` writes `logs/quality/YYYY-MM-DD.{json,md}` daily.
- Price invariant: `price > 0` and `unit_price > 0` enforced by the
  `prices_change_only` trigger.
- `basket_runs` (kind = `household` | `basic`): two benchmarks. Per chain, the
  cheapest equivalent product normalized by kg/l/ud with realistic quantities
  (42 products for a family-month, 17 for a person-week); derived products and
  implausible prices are rejected; missing items imputed at the median; only
  chains with >=90 % coverage can win. Prices are online/store-default and may
  vary by province.

## Infrastructure

```
User's PC (Arch Linux, Core Ultra 7, 32GB)
├── PostgreSQL (port 5432)
├── FastAPI server (port 8000)
│   ├── /api/search, /api/products, /api/supermarkets, /api/health
│   └── /* → frontend/static/index.html
├── Systemd timers (daily scrapers: 06:00-06:45)
│   ├── mercadona.py @ 06:00
│   ├── alimerka.py --daily @ 06:15
│   ├── lidl.py + lidl_flyers.py + lidl_vision.py @ 06:15
│   ├── alcampo.py --daily @ 06:30
│   ├── bonpreu.py --daily @ 06:45
│   ├── aldi.py --daily @ 06:45
│   ├── gadisline.py --daily @ 06:45
│   ├── eroski.py --daily @ 05:30
│   └── familia.py --daily @ 05:45
└── cloudflared tunnel (exposes :8000 as public HTTPS URL)
```

No Docker for MVP. Direct Python process on Arch.

## Current scrapers

| Supermarket | Method | Products | Blockers |
|-------------|--------|----------|----------|
| Mercadona | Free REST API (Algolia) | 4,403 | None |
| Alimerka | Salesforce Demandware (auto-login) | 7,201 | None |
| Alcampo | SSR HTML extraction (`__INITIAL_STATE__`) | 14,286 | None |
| Gadisline | Next.js SSR + catalog API (`/api/v3/catalog/products/search`) | 12,020 | Galicia, no bot protection ✅ |
| SPAR Gran Canaria | TisaOne GraphQL (`/api/graphql`, sin auth) | 5,157 | Canarias; otras regionales son otros sites |
| Ahorramas | Salesforce Commerce Cloud (SSR, `?start&sz=100`) | 6,041 | Madrid; sin login |
| BM Supermercados | API JSON (`/api/rest/V1.0/catalog/product`) | 8,117 | País Vasco/Cantabria/Navarra/La Rioja/Burgos; SPA con API pública |
| Hiperdino | Magento GraphQL (`/graphql`) | 9,414 | Canarias; GraphQL público |
| Bon Preu / Esclat | Next.js SSR (`__INITIAL_STATE__`) | 3,280 | Catalan only |
| Aldi | AEM SSR + Playwright (offers page, 4 date anchors) | 161 | Offers only, no full catalogue |
| Carrefour | EmpathyX + Cloudflare Turnstile | — | BLOCKED (B2B API key needed) |
| Dia | Akamai Bot Manager | — | BLOCKED (headed Chromium needed) |
| Eroski | Apache Tapestry 5 (GCP) | 4,113+ (running) | ✅ SSR, no bot protection |
| Familia Online | Apache Tapestry 5 (GCP) | 0 (running) | ✅ Same platform as Eroski |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Server status |
| GET | `/api/supermarkets` | List supermarkets with data |
| GET | `/api/search?q=leche&limit=20` | Search products (optional `&supermarket=alimerka`) |
| GET | `/api/products/{id}` | Product detail + price history |
| GET | `/api/matchings` | Product matching groups (equivalent products across supermarkets) |
| GET | `/api/cart/optimize?ids=id1,id2&supermarkets=mercadona,alcampo` | Cheapest combination |
| GET | `/api/brands?q=danone` | Brand search
| GET | `/api/offers?limit=40&offset=0&supermarket=&category=&food=true&min_discount=0.08` | Real offers (MV `product_offers`) |
| GET | `/api/products-batch?ids=id1,id2` | Latest price for several products (watchlist) |
| GET | `/api/basket` | Monthly standard-basket benchmark (`basket_runs`) |

## Future (post-MVP)

- Product matching table (LLM groups equivalent products across supermarkets) ✅ done
- Shopping list optimizer (cheapest combination across all supermarkets) ✅ done
- User-contributed prices with trust scores
- Pluggable scraper adapter interface (community contributions)

## Non-goals

- No app stores (not Google Play, not Apple, not F-Droid)
- No user-uploaded images (legal liability)
- No real-time scraping (daily batch sufficient)
- No commercial API dependencies
- No Docker for MVP
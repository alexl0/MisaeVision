# Architecture

## Project Vision

Open-source supermarket price comparison app. User enters a shopping list, app finds the cheapest combination across supermarkets considering current prices and promotions. Community-driven: anyone can contribute scrapers for their local supermarkets.

## System Overview (MVP)

```
┌──────────────────────────────────────────────────────┐
│                   Data Ingest                          │
│  Daily cron (server or GitHub Actions)                │
│  ├── mariodi84 RapidAPI → normalize → insert into DB  │
│  └── (future: community scraper adapters)             │
└──────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────┐
│              PostgreSQL Database                        │
│  Products | Prices (per-store, per-date) | Stores      │
│  Categories | Users (hash only) | Contributions        │
│  Images: supermarket API thumbnails (no user uploads)  │
└──────────────────────────────────────────────────────┘
                         │
                    FastAPI REST API
                         │
                         ▼
┌──────────────────────────────────────────────────────┐
│  Frontend (PWA first, Flutter if traction)             │
│  - Search products across all supermarkets             │
│  - Price comparison (per-store, per-date)              │
│  - Shopping list with basket optimizer                 │
│  - Price history charts                                │
│  - Offline cache of last snapshot                      │
└──────────────────────────────────────────────────────┘
```

## Stack Decisions

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Backend | Python + FastAPI | User knows Python. All Spanish scrapers are Python. FastAPI auto-generates Swagger docs. Async. |
| Database | PostgreSQL | Concurrent writes from scrapers. JSON columns for flexible product data. Serves API directly. Standard, boring, proven. |
| Frontend | PWA (first) → Flutter | PWA requires zero app store. Test concept fast. Flutter later for F-Droid + native. |
| Infra | PC local + Cloudflare Tunnel | Core Ultra 7 + 32GB RAM beats any €5 VPS. Tunnel gives HTTPS without fixed IP. Free. |
| Images | API thumbnails only | No user uploads (legal/moderation liability). Thumbnails ~160MB total — negligible. |

## Data Model (provisional)

- **Product**: id (UUID), name, category_id, brand, unit, thumbnail_url, source (api/scraper)
- **Price**: product_id, store_id, price, unit_price, captured_at, is_promotion, promotion_details, source_trust (0-1)
- **Store**: id, name, chain, country, region, address
- **Category**: id, name, parent_id (hierarchical)
- **User**: hash(id), trust_score (0-1), contributions[]
- **Contribution**: type (price/photo/store), product_id, value, submitted_at, verified

## Infrastructure

```
User's PC (Arch Linux)
├── FastAPI server (port 8000)
├── PostgreSQL (port 5432)
├── Daily cron → python ingest.py (pulls RapidAPI → DB)
└── Cloudflare Tunnel → public HTTPS URL
```

No Docker for MVP. Direct Python process on Arch. Cloudflare Tunnel (`cloudflared`) provides the public endpoint without port forwarding or fixed IP.

## Future (post-MVP)

- Pluggable scraper adapter interface (community contributions)
- User-contributed prices with trust scores
- Conflict resolution between sources
- F-Droid mobile app (Flutter)
- Migrate to VPS when traffic requires it

## Non-goals (MVP)

- User-uploaded images (legal liability)
- Real-time scraping (daily batch is sufficient)
- Community adapter interface (premature)
- iOS App Store (deferred until Android/PWA proves concept)

# Architecture

## Project Vision

Open-source supermarket price comparison app. User enters a shopping list, app finds the cheapest combination across supermarkets considering current prices and promotions. Community-driven: anyone can add scrapers for their local supermarkets.

## Design Principles

- **Pluggable data sources**: Scrapers/adapters are isolated modules, one per supermarket per country
- **Privacy-first**: No personal data collection. User identity via hashes, not phone/email
- **Reproducible builds**: Deterministic builds, F-Droid compatible
- **Open data**: All price data is openly accessible (no paywalls)
- **Community governance**: Anyone can contribute a scraper via PR

## Data Sources Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Adapter Interface                    │
│  (getProducts, getPrice, getPromotions, getCategories)│
└─────────────────────────────────────────────────────┘
         ▲              ▲              ▲
         │              │              │
┌─────────┐    ┌──────────┐    ┌──────────┐
│Mercadona│    │ Carrefour │    │ Alimerka │   ...
│ Adapter │    │  Adapter  │    │  Adapter │
│ (API)   │    │ (VTEX)   │    │(Demandware)│
└─────────┘    └──────────┘    └──────────┘
```

### Mercadona
- Public API at `https://tienda.mercadona.es/`
- Algolia search (public app ID + key)
- Prices by warehouse (e.g. mad1, bcn1, vlc1)
- Existing OS client: mercapy (Python, MIT)

### Alimerka
- Uses Salesforce Commerce Cloud (Demandware)
- Online store: `https://www.alimerkaonline.es/`
- Predictable API patterns via Demandware platform

### Carrefour
- Likely uses VTEX e-commerce platform
- API access via VTEX patterns (per ratoneando-go findings)

### Dia, Alcampo, Condis
- Covered by mariodi84's RapidAPI (free, but dependency risk)
- Need independent scraper adapters

## Existing OS projects (reference)

| Project | Stars | Stack | Scope |
|---------|-------|-------|-------|
| ratoneando-go | ⭐51 | Go + Redis | Argentina, MIT |
| preciazo | ⭐25 | Rust + Svelte + SQLite | Argentina |
| mercapy | ⭐7 | Python | Mercadona only, MIT |
| cooko | ⭐0 | React Native + FastAPI | Netherlands |

## Data Model (provisional)

- **Product**: id, name, category, brand, unit, image
- **StorePrice**: product_id, store_id, price, date, is_promotion, promotion_details
- **Store**: id, name, country, region, address, chain
- **Category**: hierarchical (Alimentación > Aceites > Aceite de Oliva)
- **User**: hash(id), reputation_score, contributions[] 
- **PriceHistory**: product_id, store_id, price, timestamp

## Open Questions

- Backend language (Go / Rust / Python)?
- Frontend (Android native / Flutter / PWA)?
- Database (SQLite / PostgreSQL / hybrid)?
- Infrastructure (self-hosted / VPS / cloud)?
- Product matching across stores (same product, different names/EANs)?
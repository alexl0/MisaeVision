# System Documentation

## 1. Architecture Overview

```
┌──────────────────────────────────────────────────────────┐
│                    Data Ingest (Daily)                     │
│                                                           │
│  sources/mercadona.py                                     │
│  └─ Mercadona public API (free, no auth, no rate limit)  │
│     └─ UPSERT products, INSERT prices                     │
│                                                           │
│  sources/alimerka.py                                      │
│  └─ Alimerka Demandware AJAX (auto-login, no browser)    │
│     └─ --daily: DELETE old data → scrape all 27 cats     │
│                                                           │
│  Both run via systemd timers @ 6AM daily                  │
└──────────────────────────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────┐
│              PostgreSQL (port 5432)                       │
│                                                           │
│  stores ──┐                                              │
│  products ─┤─ prices (per product, per store, per date)  │
│  categories                                              │
│  users (hash-based, no PII)                              │
└──────────────────────────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────┐
│              FastAPI (port 8000, uvicorn)                 │
│                                                           │
│  GET /health         → {"status": "ok"}                  │
│  GET /supermarkets   → ["mercadona", "alimerka"]         │
│  GET /search?q=      → product search (ILIKE)            │
│  GET /products/{id}  → detail + price history            │
└──────────────────────────────────────────────────────────┘
                           │
                           ▼
                  PWA / Flutter (future)
```

**Host:** Local PC — Intel Core Ultra 7 155H, 32GB DDR5 RAM  
**Database:** PostgreSQL 16+, local socket + localhost TCP  
**Backend:** FastAPI over uvicorn, single process, no Docker  
**Public access:** Cloudflare Tunnel (future, `cloudflared`)

## 2. Database Schema

### `stores`
| Column | Type | Description |
|--------|------|-------------|
| id | UUID (PK) | Auto-generated |
| name | VARCHAR(255) | Display name (e.g. "online") |
| chain | VARCHAR(100) | Chain identifier (e.g. "mercadona", "alimerka") |
| country | VARCHAR(2) | ISO country code (default "ES") |
| region | VARCHAR(100) | Geographic region (nullable) |
| source_priority | INT | Tiebreaker when multiple sources report different prices (lower = more trusted) |

No UNIQUE constraint on chain in the schema — but the code inserts with `ON CONFLICT (chain)`. Since there's no explicit unique constraint, each run creates duplicate stores. This is a known minor issue (works fine in practice).

### `categories`
| Column | Type | Description |
|--------|------|-------------|
| id | UUID (PK) | Auto-generated |
| name | VARCHAR(255) | Category name |
| parent_id | UUID (FK → categories.id) | Self-referential for hierarchy (nullable) |
| supermarket | VARCHAR(100) | Chain this category belongs to |

Nullable parent_id allows root-level categories. Hierarchical structure (e.g. "Alimentación" → "Lácteos y Huevos").

### `products`
| Column | Type | Description |
|--------|------|-------------|
| id | UUID (PK) | Auto-generated |
| name | VARCHAR(500) | Product display name |
| barcode | VARCHAR(50) | EAN-13 barcode (nullable, not all sources provide it) |
| brand | VARCHAR(255) | Brand name (nullable) |
| category_id | UUID (FK → categories.id) | Category link (nullable in practice) |
| category_name | VARCHAR(500) | Denormalized category name (used instead of FK in current code) |
| supermarket | VARCHAR(100) | Chain string (e.g. "mercadona") |
| unit | VARCHAR(20) | Unit type (e.g. "kg", "L", "ud") |
| thumbnail_url | VARCHAR(1000) | Product image URL (from supermarket API) |
| source | VARCHAR(50) | Data source identifier (e.g. "mercadona_api", "alimerka_scraper") |
| source_trust | DECIMAL(2,1) | Trust score 0.0–1.0 (1.0 = official API, 0.9 = well-tested scraper) |
| external_id | VARCHAR(100) | ID in the source system (Mercadona numeric ID, Alimerka data-pid) |
| created_at | TIMESTAMP | When this record was first inserted |

**UNIQUE(source, external_id)** — prevents duplicate products from the same source. Each source is responsible for its own namespace.

### `prices`
| Column | Type | Description |
|--------|------|-------------|
| id | UUID (PK) | Auto-generated |
| product_id | UUID (FK → products.id, ON DELETE CASCADE) | Product reference |
| store_id | UUID (FK → stores.id) | Store reference |
| price | DECIMAL(12,2) | Current price in EUR |
| unit_price | DECIMAL(12,4) | Price per unit (per kg/L, etc.) |
| currency | VARCHAR(3) | ISO currency (default "EUR") |
| is_promotion | BOOLEAN | Whether this price is a promotion |
| promotion_details | TEXT | Structured promo description (see section 5) |
| source | VARCHAR(50) | Source identifier |
| source_trust | DECIMAL(2,1) | Trust score |
| captured_at | TIMESTAMP | When the price was observed (NOT when inserted) |
| created_at | TIMESTAMP | When the row was inserted |

No UNIQUE constraint on prices — same product can have the same price from the same source at different times (historical tracking). The `ON CONFLICT DO NOTHING` in the INSERT is a no-op safeguard.

**Indexes:**
- `idx_prices_product_store` — fast lookup by product + store
- `idx_prices_captured_at` — time-range queries (price history)
- `idx_products_barcode` — barcode scan lookup
- `idx_products_name` — text search backup
- `idx_products_external` — source+external_id dedup

### `users`
| Column | Type | Description |
|--------|------|-------------|
| id | UUID (PK) | Auto-generated |
| identity_hash | VARCHAR(64) | SHA256 of phone/identifier (no PII stored) |
| trust_score | DECIMAL(2,1) | 0.0–1.0, starts at 0.3 for new users |
| created_at | TIMESTAMP | Registration date |

Future use: user-contributed prices with reputation system.

## 3. Data Source: Mercadona

**Type:** Free public API, no authentication, no rate limits  
**URL:** `https://tienda.mercadona.es/api/`  
**Products:** ~4,355  
**Upsert:** Yes (re-runnable, updates names/images, inserts new prices)

### How it works

1. Fetch `GET /api/categories/` → returns sections with category trees
2. For each category: `GET /api/categories/{id}/` → returns subcategories with products
3. For each product: `GET /api/products/{id}/` → returns detail + `price_instructions`
4. Upserts product, inserts price row

### Price instructions (`price_instructions`)

The API returns structured price data:
- `unit_price` — current price
- `previous_unit_price` — previous price (for discount detection)
- `price_decreased` — boolean flag
- `bulk_price` — bulk/multi-pack price
- `unit_name` — unit type (kg, L, ud)
- `unit_size` — size info

### Promotion detection

Two promotion types detected:
1. **Price discount:** `previous_unit_price` > `unit_price` AND `price_decreased == true` → `discount:X.XX€`
2. **Bulk promo:** `bulk_price` exists AND `bulk_price * 5 < unit_price` → no separate label currently

### Trust score: 1.0

Official API, no parsing, direct JSON. Highest trust.

### Did not implement:
- Price history API (Mercadona exposes it, but not needed for MVP)
- Warehouse-specific pricing (Madrid/Barcelona/etc. — API supports it)
- Algolia search API (routed through categories instead)

## 4. Data Source: Alimerka

**Type:** Salesforce Demandware (Commerce Cloud) AJAX scraper  
**URL:** `https://www.alimerkaonline.es/`  
**Platform:** Demandware Storefront  
**Products:** ~7,345 across 27 categories + offers  
**Upsert:** No — `--daily` mode deletes all Alimerka data before re-scraping

### How it works

1. **Auto-login:** GET the homepage, then POST to `Stores-FindByZipcode` with postal code `33400` — establishes a guest session. No Chromium, no cookies file needed. The session cookie (`dwsecuretoken_Alimerka`) is maintained in-memory by `requests.Session()`.

2. **Category traversal:** Iterates through 27 hardcoded category IDs (see `CATEGORIES` list in code), ranging from root categories like "101" (Alimentación) to specific subcategories like "10101" (Aceite, Vinagre y Condimentos) plus "alimerka-148" (Ofertas).

3. **AJAX grid pagination:** Each category page loads via `Search-UpdateGrid?cgid={id}&start={N}&sz=24`. The first page is fetched to determine total page count (parsed from the full category page HTML). Subsequent pages are fetched via AJAX. Default page size: 24 products.

4. **HTML tile parsing:** Each `product-tile` div is parsed with regex:
   - `data-pid` = product ID
   - `alt` attribute = product name
   - `content` attributes in spans = prices (old price, current price)
   - `tile-image` class = thumbnail URL
   - `brand-name` class = brand
   - `tile-promotions` div = promotion text

5. **Insert:** Each parsed product is upserted by `external_id` + `source='alimerka_scraper'`. New price rows are inserted per product.

### Session management

The scraper creates a fresh `requests.Session()` on each run. The `login()` method:
- GETs the homepage to receive initial cookies
- POSTs to `Stores-FindByZipcode` with `postalCode=33400&consent=true` to establish a valid guest browsing session
- All subsequent AJAX calls reuse this session

No cookie file, no browser automation, no Selenium, no Chromium required.

### Category IDs (27)

| ID | Name | Type |
|----|------|------|
| 101 | Alimentación | Root |
| 10101 | Aceite, Vinagre y Condimentos | Sub |
| 10102 | Arroz, Legumbres y Pasta | Sub |
| 10103 | Conservas de Pescado | Sub |
| 10104 | Conservas Vegetales | Sub |
| 10106 | Lácteos y Huevos | Sub |
| 10107 | Desayunos y Dulces | Sub |
| 10108 | Panes, Masas y Harinas | Sub |
| 10109 | Pasta | Sub |
| 10110 | Sopas, caldos y cremas | Sub |
| 10111 | Paté | Sub |
| 10112 | Platos preparados y precocinados | Sub |
| 10113 | Yogures y Postres | Sub |
| 10114 | Aperitivos | Sub |
| 102 | Bebidas | Root |
| 103 | Carnicería | Root |
| 104 | Charcutería | Root |
| 201 | Fruta y Verdura | Root |
| 202 | Pescadería | Root |
| 203 | Pan y Bollería | Root |
| 204 | Congelados | Root |
| 205 | Infantil | Root |
| 206 | Mascotas | Root |
| 207 | Cuidado personal e higiene | Root |
| 208 | Limpieza y hogar | Root |
| 209 | Estilo de vida | Root |
| alimerka-148 | Ofertas | Special (promotions) |

## 5. Promotion Detection System

Both scrapers detect promotions and normalize them into a structured format stored in `prices.promotion_details`.

### Mercadona

| Condition | Promotion | `promotion_details` |
|-----------|-----------|-------------------|
| `price_decreased=true` AND `previous_unit_price > unit_price` | Price drop | `discount:X.XX€` |
| `bulk_price * 5 < unit_price` | Bulk discount | _(no label currently)_ |
| is_promo = `has_price_discount OR bulk_promo` | Boolean flag | See above |

### Alimerka

Two independent checks:

1. **Price discount:** Parsed from product tile `content` attributes. If `old_price > current_price`, calculated as `discount:X.XX€`.

2. **Promotion text:** Parsed from `tile-promotions` div inner text, normalized through `normalize_promo()`:

| Raw text | Normalized |
|----------|-----------|
| `2x1` | `2x1` |
| `3x2` | `3x2` |
| `4x3` | `4x3` |
| `5x4` | `5x4` |
| `6x4` | `6x4` |
| `2ª ud 50%` | `2nd_unit_50` |
| `2ª ud 70%` | `2nd_unit_70` |
| `2ª ud 30%` | `2nd_unit_30` |
| `2ª ud 40%` | `2nd_unit_40` |
| `2ª ud 60%` | `2nd_unit_60` |
| `3ª ud 50%` | `3rd_unit_50` |
| `3ª ud 70%` | `3rd_unit_70` |
| `3ª ud 30%` | `3rd_unit_30` |
| `lleva 3 paga 2` | `3x2` |
| `lleva 4 paga 3` | `4x3` |
| `lleva 5 paga 4` | `5x4` |
| `lleva 6 paga 4` | `6x4` |
| Any `NxM` pattern | `NxM` |
| Any `Nª ud X%` pattern | `2nd_unit_X` |

**Non-promo tags:** Labels like `lote`, `pack`, `novedad`, `eco`, `bio` are explicitly excluded from promotion detection.

**Combined format:** When both a price discount and promo text exist, they're joined with `|`:
```
discount:1.50€|2x1
```

### Trust model

| Source | `source_trust` | Rationale |
|--------|---------------|-----------|
| `mercadona_api` | 1.0 | Official API, structured JSON |
| `alimerka_scraper` | 0.9 | HTML parsing, regex extraction |

## 6. Daily Cron Flow

The `--daily` mode for Alimerka runs:
```python
def main():
    if args.clean or args.daily:
        conn = psycopg2.connect(DB_DSN)
        clean_old_prices(conn)   # DELETE FROM prices WHERE source='alimerka_scraper'
        conn.close()             # DELETE FROM products WHERE source='alimerka_scraper'
        print(f"Cleaned old Alimerka data ({c.rowcount} rows affected)")

    for cid, cname in CATEGORIES:
        AlimerkaSource(cookie_dict, cid, cname, args.max_pages).run()
```

**Why DELETE + rescrape instead of upsert?** Alimerka's catalog changes frequently — products appear/disappear daily. Upserting would leave stale products that no longer exist. A full clean-and-rescrape ensures the DB mirrors the live catalog exactly.

**Mercadona** uses upsert (no clean needed) because:
- The API always returns current products
- Old prices are preserved for history
- Products rarely disappear

### Systemd timer schedule

| Timer | Time | Delay | Action |
|-------|------|-------|--------|
| `misaevision-mercadona.timer` | Daily | +30min random | `mercadona.py` (upsert) |
| `misaevision-alimerka.timer` | Daily | +30min random | `alimerka.py --daily` (clean + rescrape) |

Both have `RandomizedDelaySec=1800` (0–30 min jitter) to avoid simultaneous load spikes.

## 7. File Reference

### Application code

| File | Lines | Purpose |
|------|-------|---------|
| `schema.sql` | 65 | PostgreSQL DDL — 5 tables, 5 indexes |
| `main.py` | 88 | FastAPI app — 4 endpoints, CORS enabled |
| `sources/mercadona.py` | 126 | Mercadona free API client — categories → products → prices |
| `sources/alimerka.py` | 361 | Alimerka Demandware scraper — auto-login, AJAX pagination, promo detection |

### Documentation

| File | Purpose |
|------|---------|
| `README.md` | Project overview, goals, stack summary |
| `SETUP.md` | Step-by-step setup guide (this file) |
| `SYSTEM.md` | System documentation (this file) |
| `ARCHITECTURE.md` | Architecture diagram, stack decisions, data model |
| `AGENTS.md` | AI agent instructions, toolchain, key decisions |
| `CONTEXT.md` | AI planning methodology, interview procedures |
| `DECISIONS.md` | Chronological engineering decisions with rationale |
| `HISTORY.md` | Project evolution narrative |
| `TASKS.md` | Active tasks, backlog, done list |
| `REFERENCE.md` | Catalog of existing projects, APIs, supermarket platforms |

### Configuration

| File | Purpose |
|------|---------|
| `opencode.jsonc` | opencode AI agent config — model, instruction files |

## 8. Hardware & Infrastructure

### Development machine
- **CPU:** Intel Core Ultra 7 155H (16 cores, up to 4.8 GHz)
- **GPU:** NVIDIA RTX Ada 500 (4GB VRAM, 30W TDP)
- **RAM:** 32GB DDR5 (~15Gi free during normal use)
- **Storage:** Multiple 5TB HDDs
- **OS:** Arch Linux

### Current deployment
- Both PostgreSQL and FastAPI run as local processes (no Docker)
- Cloudflare Tunnel (`cloudflared`) planned for public HTTPS access without port forwarding or fixed IP
- Future: migrate to VPS when traffic exceeds local capacity

### Performance characteristics
- Full Mercadona scrape: ~30–60 seconds (~4,355 products)
- Full Alimerka scrape: ~3–5 minutes (~7,345 products, ~16 API calls per category)
- FastAPI response time: <50ms for search, <10ms for health
- Database size: ~20MB for 11,700 products + prices (negligible)
- Concurrent user estimate: comfortably handles 50+ simultaneous API calls

## 9. Security Model

### Database
- PostgreSQL listens on localhost only (not exposed to network)
- Password-protected user `misae` with DB-scoped permissions
- No superuser access from the app

### API
- CORS: wide open (`allow_origins=["*"]`) — acceptable for local development. Restrict before Cloudflare Tunnel deployment.
- No authentication on endpoints (MVP. Future: API token or CF Access)
- No user-uploaded content (by design — eliminates moderation/Safety/DSA liability)

### Data sources
- Mercadona: read-only public API, no credentials stored
- Alimerka: ephemeral guest session, no credentials stored

### Identity
- No emails, no phone numbers stored
- Future user identity: SHA256 hash only
- Trust scores allow community contribution without identity verification

## 10. Known Limitations & Technical Debt

1. **Stores table has no UNIQUE on chain** — each scrape run creates duplicate store rows (harmless in practice since prices reference by UUID).
2. **Products.category_id not populated** — the FK exists in schema but scrapers set `category_name` as a string instead.
3. **Prices have no UNIQUE constraint** — same product+store+time can theoretically have duplicate rows (ON CONFLICT DO NOTHING prevents the insert but has no dedup).
4. **Mercadona warehouse selection** — currently scrapes default warehouse only (likely Madrid/Alcobendas).
5. **Alimerka promos are best-effort** — regex-based HTML parsing can miss edge cases or malformed promo tags.
6. **No price history pruning** — daily runs accumulate price rows indefinitely. A retention policy (e.g. 365 days) should be added.
7. **Hardcoded zip code 33400** — Alimerka prices may vary by region. The scraper always uses Avilés/Gozón area.
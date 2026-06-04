# Reference: Existing Projects, APIs & Tools

Comprehensive inventory of everything relevant to supermarket price comparison.
Last updated: 2026-06-04

---

## 1. Open Source: Supermarket-specific data libraries

Projects that provide programmatic access to specific supermarket data.

### mercapy
- **Stars:** ⭐7 | **License:** MIT | **Stack:** Python
- **Author:** jtayped
- **URL:** https://github.com/jtayped/mercapy
- **Scope:** Mercadona only (Spain)
- **How it works:** Uses Mercadona's public API at `https://tienda.mercadona.es/` with Algolia search (public app ID: `7UZJKL1DJ0`). Prices by warehouse (mad1, bcn1, vlc1, etc.). Supports search, categories, recommendations, new arrivals, product details (price history, images, bulk pricing).
- **Why it matters:** Mercadona has a public API — no HTML scraping needed. Can use as a dependency or architectural reference.

### mercaapi
- **Stars:** ⭐10 | **License:** MIT | **Stack:** Python (FastAPI)
- **Author:** m0wer
- **URL:** https://github.com/m0wer/mercaapi | Live: https://mercaapi.sgn.space/api/docs
- **Scope:** Mercadona only (Spain)
- **How it works:** Self-hosted FastAPI server that pulls Mercadona data and enriches it with nutritional info. Docker + docker-compose. Has price history tracking.
- **Why it matters:** Shows how to build a self-hosted API tier on top of raw supermarket data. Can run on your own infra.

### supermarket-mercadona-scraper
- **Stars:** ⭐7 | **License:** (none stated) | **Stack:** Python (SeleniumBase, BeautifulSoup)
- **Author:** vgvr0
- **URL:** https://github.com/vgvr0/supermarket-mercadona-scraper
- **Scope:** Mercadona only (Spain)
- **How it works:** Selenium scraper with anti-detection. Input postal code, outputs CSV. Headless mode supported.
- **Why it matters:** Reference for HTML-based scraping approach (less reliable than API approach).

---

### Supermarket-Price-Scraper (Spain)
- **Stars:** ⭐13 | **License:** (none stated) | **Stack:** Python
- **Author:** joseluam97
- **URL:** https://github.com/joseluam97/Supermarket-Price-Scraper
- **Scope:** Spain (Mercadona, Carrefour, Dia)
- **How it works:** Scrapes product data using cookies for auth. Outputs Excel files with product info, prices, and barcodes.
- **Why it matters:** Third OS project for Spanish supermarkets. Uses cookies which suggests these supermarkets require session auth for full data.

## 2. Open Source: Full price comparison projects

### ratoneando-go
- **Stars:** ⭐51 | **License:** MIT | **Stack:** Go + Redis
- **Author:** matiasbontempo
- **URL:** https://github.com/matiasbontempo/ratoneando-go | Live: https://ratoneando.ar
- **Scope:** Argentina
- **How it works:** Scraper-per-supermarket pattern (Carrefour Argentina, Coto, etc.). Uses VTEX platform scraper (relevant for Carrefour ES). Gin web framework, Redis caching. Has `decode_vtex` and `verify_vtex` tooling.
- **Why it matters:** Closest architecture to what we need. Shows VTEX scraping approach. Go is relevant for our stack decision.

### preciazo
- **Stars:** ⭐25 | **License:** (none stated) | **Stack:** Rust + Svelte + SQLite
- **Author:** catdevnull
- **URL:** https://github.com/catdevnull/preciazo | Live: https://preciazo.nulo.lol
- **Scope:** Argentina
- **How it works:** Rust scraper (rewritten from JS for reliability), SQLite DB, Svelte frontend. Dockerized.
- **Why it matters:** Architecture reference. Rust scraping is interesting for our "minimal dependencies" ethos. Web frontend + backend separation.

### food-scraper (UK — Ocado)
- **Stars:** ⭐21 | **License:** (none stated) | **Stack:** Python (click, httpx)
- **Author:** codeinthehole
- **URL:** https://github.com/codeinthehole/food-scraper
- **Scope:** UK (Ocado)
- **How it works:** "Git scraper" — fetches prices daily via GitHub Actions, commits changes to the repo. Generates price charts (PNG), product detail pages (md), and a timeline. 1,636 commits of price history.
- **Why it matters:** Novel architecture: Git itself becomes the database. The price history is in the commit history. Super lightweight — no server needed, just GitHub Actions cron.

### Boozio-UK-Supermarket-Scraper (UK)
- **Stars:** ⭐16 | **License:** (none stated) | **Stack:** PHP
- **Author:** ciarans
- **URL:** https://github.com/ciarans/Boozio-UK-Supermarket-Scraper
- **Scope:** UK (Sainsbury's, Asda, Tesco, Waitrose, Ocado, Morrisons)
- **Architecture:** One scraper class per supermarket, unified interface. Uses supermarket internal product IDs. Returns JSON/XML/Array.
- **Why it matters:** Scraper-per-supermarket pattern identical to what we'd design. Multi-supermarket comparison via unified API.

### SupermarketScraper (Netherlands)
- **Stars:** ⭐27 | **License:** MIT | **Stack:** Python
- **Author:** tonsmets
- **URL:** https://github.com/tonsmets/SupermarketScraper
- **Scope:** Netherlands (multiple supermarkets)

### israeli-supermarket-scarpers (Israel)
- **Stars:** ⭐33 | **License:** MIT | **Stack:** Python
- **Author:** OpenIsraeliSupermarkets
- **URL:** https://github.com/OpenIsraeliSupermarkets/israeli-supermarket-scarpers
- **Scope:** Israel
- **Why it matters:** Shows the global pattern — each country has developers doing this independently.

### GroceryCompare (New Zealand)
- **Stars:** ⭐10 | **License:** (none stated) | **Stack:** Python (Flask)
- **Author:** jesmcc
- **URL:** https://github.com/jesmcc/GroceryCompare
- **Scope:** New Zealand
- **Architecture:** Flask web app comparing grocery prices. One scraper per supermarket.
- **Stars:** ⭐0 | **License:** (none stated) | **Stack:** Python + React Native + FastAPI
- **Author:** StephanSmak
- **URL:** https://github.com/StephanSmak/cooko
- **Scope:** Netherlands (AH, Jumbo, Lidl, Aldi)
- **How it works:** Price scrapers + recipe scoring + receipt OCR. Has PLAN.md with their architecture thinking.
- **Why it matters:** React Native + FastAPI stack reference. Multi-supermarket European project.

### scrapper-supermercados (Paraguay)
- **Stars:** ⭐23 | **License:** (none stated) | **Stack:** Python
- **Author:** matiasinsaurralde
- **URL:** https://github.com/matiasinsaurralde/scraper-supermercados
- **Scope:** Paraguay
- **Why it matters:** Shows supermarket scraping is a global pattern.

---

## 3. Open Source: Minor/Incomplete projects (inspiration only)

| Project | Stars | Stack | What it does |
|---------|-------|-------|-------------|
| `spain-supermarket-prices` (Ziruxltd) | 0 | JS | Likely related to mariodi84's RapidAPI |
| `supermarket` (enekoegiguren) | 0 | Jupyter Notebook | Price analysis + prediction |
| `supermarketComparator` (adriviciano) | 0 | JS+Python | Shopping list comparator (Dia, Lidl, Mercadona scrapers) |
| `tickremento` (1fbr) | 0 | HTML | Inflation impact study on Spanish supermarket prices |
| `spanish_supermarket_data` (jbrenesAI) | 0 | Python | Historical data collection for analysis |

---

## 4. Commercial / Private alternatives (NOT open source)

### soysuper.com
- **Type:** Private company | **Since:** ~2014
- **URL:** https://soysuper.com
- **Coverage:** Mercadona, Carrefour, Alcampo, DIA, Eroski, Condis, El Corte Inglés, Hipercor, Caprabo (~100k+ products)
- **Features:** Shopping list creation, price comparison across supermarkets, online delivery ordering. Shows "average prices" not exact. Android + iOS apps.
- **Why it matters:** Proves the concept works in Spain. Shows what a mature product looks like.

### pepesto.com
- **Type:** Paid API (Stripe credits) | **Since:** ~2024?
- **URL:** https://www.pepesto.com
- **Coverage:** 27 chains across 13 European countries. Carrefour ES live, Mercadona "soon"
- **Pricing:** Pay-as-you-go credits via Stripe
- **Why it matters:** Shows there's a European market for this data. Architecture reference (one API, multiple chains, normalized schema).

### mariodi84 RapidAPI: Spain Supermarket Prices
- **Type:** Paid API (RapidAPI marketplace) | **Since:** ~March 2026
- **URL:** https://rapidapi.com/mariodi84/api/spain-supermarket-prices
- **Pricing:** BASIC: $0/mo (20 req/hr, 10,240 MB/mo), PRO: $9/mo, ULTRA: $29/mo, MEGA: $79/mo
- **Coverage:** 5 supermarkets (Mercadona ~4,908, Carrefour ~7,713, Alcampo ~7,563, Condis ~7,419, Dia ~4,565) = ~32k products total
- **Mercadona regional warehouses:** 12 (bcn1, mad1, vlc1, svq1, bil1, zrg1, gra1, mal1, mur1, pam1, alc1, vll1)
- **Update frequency:** Daily price snapshots
- **Price history:** Up to 365 days
- **NOT open source.** Single maintainer (mariodi84). Dependency risk.
- **Key endpoints tested (all working):**
  - `GET /supermarkets` → list of supermarkets with product counts
  - `GET /search?q=leche&limit=3` → search across all supermarkets
  - `GET /products?supermarket=mercadona&limit=3` → paginated product list
  - `GET /products/{id}/prices/latest` → latest prices per store
  - `GET /products/{id}/prices?limit=3` → price history
  - `GET /categories?supermarket=carrefour` → category tree per supermarket
  - `GET /compare?ids=id1,id2` → side-by-side comparison
- **Sample product response fields:** id, external_id, supermarket, name, slug, category_name, subcategory_name, unit_size, is_new, is_pack, thumbnail_url
- **Sample price response fields:** store_id, price, unit_price, captured_at (ISO-8601), captured_date
- **Categories:** per-supermarket, hierarchical with product counts per subcategory

### actowizsolutions.com — Grocery Price Scraping API
- **Type:** Commercial enterprise scraping service
- **URL:** https://www.actowizsolutions.com/grocery-price-scraping-api-spain-us.php
- **Relevance:** Low. This is a custom-built API for a specific client (a meal intelligence platform). Not a reusable product. Pricing unclear, likely expensive. Their Carrefour dataset appears UAE-based, not Spain.
- **Sample data structure shown:** Country, Retailer, City, Product Name, Size, Price, Currency, Promotion, In Stock

---

## 5. Supermarket platform types (API patterns)

Understanding which e-commerce platform each supermarket uses determines how we access their data.

| Supermarket | Platform | API Type | Prices vary by? | Scraper |
|-------------|----------|----------|-----------------|---------|
| **Mercadona** | Custom (Algolia) | Public REST API (free, unlimited) | Warehouse/region (mad1, bcn1, etc.) | ✅ `mercadona.py` |
| **Alimerka** | Salesforce Commerce Cloud (Demandware) | Structured API, auto-login via Stores-FindByZipcode | Likely by store | ✅ `alimerka.py` |
| **Alcampo** | Custom (React SPA + CloudFront) | SSR `__INITIAL_STATE__` (414KB) | National online | ✅ `alcampo.py` |
| **Lidl** | Custom (Vue SPA + MyraCloud) | Homepage SSR (9 prods) + Playwright flyers + Qwen VL | National online | ✅ `lidl.py` + `lidl_flyers.py` + `lidl_vision.py` |
| **Bon Preu / Esclat** | Custom (Next.js + GraphQL) | SSR `__INITIAL_STATE__` (358KB), 30 prods/category | Catalonia | ✅ `bonpreu.py` |
| **Eroski** | Apache Tapestry 5.6.2 (Java) | AJAX zone updates, no REST API | National | 🟡 Viable (session+CSRF) |
| **Gadisline** | Custom (Next.js + headless CMS) | SSR `__NEXT_DATA__` + catalog API (`/api/v3/catalog/products/search`) | Galicia | ✅ `gadisline.py` |
| **Aldi** | AEM (Adobe) + Algolia | Playwright offers page, 4 date anchors, structured prices | National | ✅ `aldi.py` |
| **Carrefour** | Custom (EmpathyX search) | EmpathyX SaaS + Cloudflare Turnstile | Unknown | ❌ BLOCKED |
| **Dia** | Custom (Next.js + Vike) + Akamai | REST API `/api/v1/` + `/api/v2/` | National online | ❌ BLOCKED |
| **Condis** | Next.js + Auth.js + EmpathyX | OAuth2 gate, anonymous session + RSC payloads | Catalonia | ❌ BLOCKED (OAuth2 gate) |
| **El Corte Inglés** / **Supercor** | Custom (Contebio) + Akamai EdgeSuite | SSR + Contebio API | National | ❌ BLOCKED (Akamai) |
| **Consum** | Unknown + Incapsula (Imperva) | Unknown | Valencia | ❌ BLOCKED (Incapsula) |

### EmpathyX (Carrefour)
- Carrefour Spain uses **EmpathyX** (empathy.co) as its search platform, NOT VTEX
- SPA powered by EmpathyX search SaaS — API pattern: `https://api.{env}.empathy.co/search/v1/query/{instance}`
- Protected by Cloudflare Turnstile — curl and headless browsers get 403. Only headed Chromium bypasses with user-solved CAPTCHA
- EmpathyX also used by Alcampo, Eroski, and other Spanish retailers

### Dia — Akamai Bot Manager (BLOCKED)
- Dia uses **Akamai Bot Manager** (`_abck` + `bm_sz` cookies) — all API calls return 404 from curl
- SPA built with Vike (Vue SSR framework), microservices architecture
- Known API endpoints: `/api/v1/search-back`, `/api/v1/common-aggregator`, `/api/v2/home-back`, `/api/v1/cart`
- All endpoints protected by Akamai — curl and Python requests get 404 even with session cookies
- **Inviable without headed Chromium + user CAPTCHA resolution**, same as Carrefour

### Alcampo — CloudFront + SSR (VIABLE)
- Alcampo uses **AWS CloudFront** — no bot protection detected
- Full SSR with `window.__INITIAL_STATE__` containing 414KB of Redux state
- Categories: 348 categories in nested tree with UUID references
- Product catalogue accessible via SSR data (productEntities, catalogue)
- React SPA at `alcampo.es` with backend API at `compraonline.alcampo.es`
- **Viable to scrape**: extract categories from SSR, fetch product lists via API or category pages

### Lidl — MyraCloud + Vue SPA (LIMITED VIABILITY)
- Lidl uses **MyraCloud** CDN — no bot protection, responds 200
- Vue 3 SPA with SSR homepage containing ~9 Deal of the Day products
- Products embedded in HTML as escaped JSON in `data-grid-data` attributes
- Category pages (e.g., `/c/alimentacion/s10068374`) are 800KB+ but products load via JS
- Product API unknown — search endpoint not exposed, no public REST API found
- **Viable for homepage deals only** (~9 products). Full catalogue requires JS rendering

### VTEX platform
- Used by Carrefour LATAM (not Spain) and many Latin American retailers
- Predictable API patterns (ratoneando-go has decode/verify tools for VTEX hashes)
- Requires extracting API hash from the website (rotates periodically)

### Demandware (Salesforce Commerce Cloud)
- Used by Alimerka
- Standard REST APIs
- URL pattern: `on/demandware.store/Sites-{SiteName}-Site/{locale}`

---

## 6. Lessons from existing projects

### What mercapy teaches us
- Mercadona's API is freely accessible — no auth, no API key needed
- Algolia search with public credentials embedded in the web app
- Prices are per-warehouse, not national
- Product IDs exist and are stable

### What ratoneando-go teaches us
- Architecture: one scraper module per supermarket, shared utilities
- VTEX requires hash extraction and periodic renewal
- Redis caching improves performance significantly
- Go performs better than Node for scraping (author rewrote from Node → Go)

### What preciazo teaches us
- Rust scrapers are more reliable than JS for HTML scraping
- SQLite works well for single-server deployment
- Svelte frontend is lightweight and fast

### What soysuper tells us about the market
- The concept works and has users since 2014
- They focus on online delivery, not just price comparison (different niche)
- They show "average prices" — price accuracy is a known problem

---

## 7. Global landscape: Open source supermarket projects by country

```
🇪🇸 Spain (6 projects)     — mercapy, mercaapi, Supermarket-Price-Scraper, supermarket-mercadona-scraper, supermarketComparator, RapidAPI
🇦🇷 Argentina (3)          — ratoneando-go, preciazo, scraper-supermercados
🇬🇧 UK (3)                 — food-scraper (Ocado), Boozio (6 supers), plus Pepesto (commercial)
🇳🇱 Netherlands (2)        — SupermarketScraper, cooko
🇳🇿 New Zealand (3)        — GroceryCompare, countdown-scraper, pakn-scraper, warehouse-scraper
🇮🇱 Israel (1)             — israeli-supermarket-scarpers
🇦🇺 Australia (2)          — coles-scraper
🇹🇳 Tunisia (1)            — Supermarket-Scraper-Tunisie
🇵🇾 Paraguay (1)           — scraper-supermercados
```

**The pattern is clear:** Every country has its own developers building scrapers for local supermarkets. None of these projects talk to each other. A global platform with pluggable adapters would unite these efforts.

## 8. Gaps in the existing landscape

| What's missing | Why we should build it |
|---------------|----------------------|
| **Open source** — all existing tools are either private, paid, or single-supermarket | Community-driven, transparent, auditable |
| **Multi-country architecture** — existing projects are country-specific | Pluggable adapters let anyone contribute their local supermarkets |
| **User-contributed data** — no existing project accepts user price reports | More coverage, especially for small/local shops |
| **Privacy-first** — existing apps require accounts, email, phone | Hash-based identity, no personal data |
| **F-Droid** — no existing app is on F-Droid | Reproducible builds, no Google dependency |
| **Price history** — only the RapidAPI offers this, and it's a paid dependency | Historical data enables trend analysis and fraud detection |
| **Shopping list optimizer** — no existing tool does cross-store basket optimization | This is the killer feature: "spend €200 but pay €160" |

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

## 2026-05-28 (late): Dia investigation + Lidl scraper + scrapeability map
- **Dia**: full Akamai Bot Manager protection (`_abck` + `bm_sz`). Same as Carrefour — **inviable without headed Chromium**. Internal API: Vike SPA with microservices (`/api/v1/search-back`, `/api/v1/common-aggregator`, `/api/v2/home-back`), all blocked.
- **Lidl scraper** (sources/lidl.py): MyraCloud CDN, Vue 3 SPA, homepage SSR has ~9 Deal of the Day products embedded as HTML-escaped JSON. Extracts erpNumber, name, price, oldPrice via regex.
  - Limitation: only homepage products (~9). Full category catalogue loads via JS — API endpoint unknown.
  - Systemd timer created: misaevision-lidl @ 06:15
- **Alcampo**: AWS CloudFront, React SPA with full SSR (`window.__INITIAL_STATE__` = 414KB of Redux state). 348 categories with UUID refs. Product data available in SSR. Backend at `compraonline.alcampo.es`. **Viable** but complex extraction.
- **REFERENCE.md** updated with per-supermarket scrapeability classification (BLOCKED/VIABLE/LIMITED)
- DB: 11,681 products (4,323 Mercadona + 7,349 Alimerka + 9 Lidl), 47,364 prices, 11,505 promos

## 2026-05-28 (late II): Lidl flyers + Alcampo scraper init
- **Lidl flyers** (sources/lidl_flyers.py): full Playwright-based scraper for weekly flyers
  - Detects active flyers from overview page, downloads each page at 2400x2400px via retina viewport
  - State tracking in `~/.local/share/misaevision/flyers.json` — skips already-downloaded flyers
  - 4 flyers downloaded: 2 alimentación (48+40 pages) + 2 bazar (36+36 pages) = 160 pages, 503MB
  - Requires Playwright + Chromium (installed in `venv/bin/python3`)
  - Systemd: misaevision-lidl.service combines lidl.py + lidl_flyers.py
- **Alcampo scraper** (sources/alcampo.py): extracts productEntities from `__INITIAL_STATE__` in SSR category pages
  - 50 products per page with name, brand, price, unit price, image, category path
  - Uses 27 top-level categories from homepage state
  - API at compraonline.alcampo.es blocks requests (403) — SSR is the only working method

## 2026-05-28: Technical difficulties and workarounds

### Dia: Akamai Bot Manager (BLOCKED)
- We tried three approaches, all failed:
  1. **curl with session cookies**: Akamai returns 404 for all `/api/v1/*` and `/api/v2/*` endpoints.
  2. **headless Chromium via browse**: also 403. Akamai detects Playwright/Chromium headless fingerprints.
  3. **cookie-import from real browser**: no Chromium installation found on this PC to import cookies from.
- **Conclusion**: Dia requires headed Chromium with a real user session, or a residential proxy. Too complex for now. Deferred.

### Lidl homepage scraper: only 9 products
- The SSR HTML of `lidl.es` only contains ~9 Deal of the Day products embedded as HTML-escaped JSON.
- Category pages (e.g., `/c/alimentacion/s10068374`) are 800KB+ but products load via Vue 3 JS — not in SSR.
- The product API endpoint is not exposed. **Scraper limited to homepage deals only**.

### Lidl flyers: many failed attempts
- **Attempt 1**: Download images via curl → 403. imgproxy.leaflets.schwarz blocks direct access.
- **Attempt 2**: `$B download --navigate` → times out, no files saved.
- **Attempt 3**: `$B scrape images` → works but only gets 1200x1200px (1x), and only loads ~3 pages at a time.
- **Attempt 4**: Navigate to the 2x image URL directly → no cookie/session → 5KB placeholder.
- **Attempt 5**: Click "Página siguiente" 46 times → refs invalidated after first click, all 46 screenshots identical.
- **Solution**: `viewport --scale 2` forces the browser to request 2x images from srcset. Then navigate to each `/view/flyer/page/N` URL and screenshot the `.img` element. This gives sharp 2400x2400px images.
- **Final approach**: Playwright script navigating page by page with retina viewport. Works reliably.

### Alcampo: SSR with protection
- `compraonline.alcampo.es/api/*` all return 403 (CloudFront protection).
- But the SSR HTML at `/categories/{slug}/{id}` has full product data in `window.__INITIAL_STATE__`:
  - `productEntities` dict with 50 products: name, brand, price (current+unit), image, category path.
  - 655 subcategories mapped in the homepage state, organized by UUID references.
- **Challenge**: slugs must match the URL exactly (with accent-free ASCII). Subcategory slug generation needs fixing.
- **Scraper built but not yet DB-tested** due to slug matching edge cases.

## 2026-05-29: Alcampo working + all systemd timers live + docs completed
- **Alcampo scraper fixed**: `parse_state()` rewritten with `json.JSONDecoder.raw_decode` — instant parsing, no loop.
- **344 categories flattened** from homepage `__INITIAL_STATE__`, each scraped for up to 50 products.
- **10,859 Alcampo products** in DB (14,274 prices), 14,224 total products across all supermarkets.
- **Systemd timer for Alcampo** created: `misaevision-alcampo.timer` @ 06:30 with `--daily` (clean + rescrape).
- **All 4 timers installed + enabled**: mercadona (06:00), alimerka + lidl (06:15), alcampo (06:30).
- **SETUP.md** heavily expanded:
  - Playwright + Chromium install guide added (section 7.1)
  - Scraper maintenance guide (section 7.2): failure modes + recovery for each scraper, SSR explanation
  - Systemd section simplified: single copy command + schedule table
  - File structure updated with all 5 scrapers
- **HISTORY.md** updated with Alcampo technical difficulties (raw_decode fix, rfind false positives, slow loop).
- **Git commits**: `f247c1a` (Alcampo working), `fc21c87` (.gitignore).
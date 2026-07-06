# Project History

## 2026-05-22: Bootstrap
- Created repo with doc skeleton. Installed opencode, bun, GStack, Playwright.

## 2026-05-23: Tooling + provider
- Configured GStack. Caveman REJECTED (incompatible). Crypto payment flow verified.

## 2026-05-24: Research phase
- Surveyed all OS supermarket projects. Found Mercadona's public API.
- Tested mariodi84 RapidAPI: 5 supers, 32k products, all endpoints working.
- Created REFERENCE.md catalog.

## 2026-05-26: Pre-implementation decisions
- Stack: Python + FastAPI + PostgreSQL + Cloudflare Tunnel.
- No user images (EU DSA liability). Stop researching, start building.

## 2026-05-27: Implementation start
- schema.sql created and applied. Mercadona scraper working (4,355 products).
- FastAPI backend with search/product detail/supermarket endpoints.
- SETUP.md created.

## 2026-05-27: Alimerka scraper + DB seeded
- Alimerka scraper using gstack Chromium for guest login. 7,345 products.
- DB: 11,700 products total.

## 2026-05-28: Automated login + daily cron + investigations
- Alimerka auto-login (no Chromium needed). Systemd timer at 06:00.
- Carrefour: identified EmpathyX + Cloudflare Turnstile — BLOCKED.
- Dia: Akamai Bot Manager — BLOCKED.
- Lidl: homepage scraper (~9 products), MyraCloud CDN.
- Alcampo: AWS CloudFront, SSR viable.
- Product matching strategy documented.

## 2026-05-29: Alcampo working + all systemd timers
- Alcampo scraper: 10,859 products from 344 categories via `__INITIAL_STATE__` SSR.
- All 4 systemd timers installed (mercadona 06:00, alimerka 06:15, lidl 06:15, alcampo 06:30).
- SETUP.md expanded with Playwright guide + scraper maintenance.
- Lidl flyer downloader: Playwright, 2400px retina, 160 pages.

## 2026-06-01: Frontend + vision pipeline + deployment

### Frontend (Svelte 5 + Vite)
- Decision: no Flutter, no app stores, no Google dependencies.
- Created `frontend/` with Vite + Svelte 5 template.
- Pages: Search (debounced), ProductDetail (price history), ShoppingList (cart with +/-).
- Components: NavBar (sticky, cart counter), SearchBar, ProductCard.
- Stores: `page` (router), `cart` (add/remove/quantity/total).
- Build output: 47KB JS + 4.7KB CSS → `frontend/static/`.

### Backend restructuring
- API endpoints moved under `/api/` prefix.
- FastAPI serves frontend static files for all other routes.
- CORS open.

### Lidl flyers: real images
- Switched from Playwright screenshots to real imgproxy JPEG download.
- 20× smaller files. Better OCR quality.

### Lidl vision pipeline
- First run: 615 products from 3 flyers, $0.033 total.
- Default model: Qwen VL 8B (open source, Apache 2.0).
- Cost: ~$0.06/month for weekly flyers.

### Infrastructure
- `cloudflared` installed (Apache 2.0, from Arch repos).
- Quick Tunnel working: `cloudflared tunnel --url http://localhost:8000`.

### Provider fix
- Removed `:DeepInfra` suffix from opencode.jsonc (was causing 502 timeouts on long responses).

### DB totals
- 23,233 products, 62,363 prices, 11,824 promotions.

## 2026-06-02: ShoppingList + cart optimization + frontend fixes

### Shopping list optimizer
- `/api/cart/optimize` endpoint: given product IDs (optionally filtered by supermarket), computes cheapest combination across all stores.
- Returns per-store totals and line-item breakdown with price deltas.

### Frontend improvements
- ShoppingList page: +/- quantity, remove button, total per item + cart total.
- External link icon (🔗) on each product → opens `source_url` in new tab.
- CSS polish: sticky cart summary at bottom.
- `min-width: 70rem` on body to prevent mobile layout.
- ProductDetail page with price history table + source link.

### Navigation
- `onNavigate` pattern: Search → ProductDetail passes `onNavigate` prop (instead of pushing onto Svelte store). ShoppingList uses same pattern.
- "Volver" button on ProductDetail returns to previous page.

## 2026-06-03: Product matching with DeepSeek

### Matcher pipeline
- `sources/matcher_deepseek.py`: fetches all products from DB, generates fingerprints (lowercased name tokens), calls DeepSeek to group equivalent products.
- First run: 550 groups, 1,395 matched products. Cost: ~$0.03.
- `/api/matchings` endpoint: returns all matched groups.
- Matchings frontend page (Svelte): accordion-style expand/collapse per group.
- `fingerprint()` improved to include brand tokens (e.g., "chips ahoy galletas" instead of just "galletas") → 594 cross-supermarket candidates.

### Thumbnails in UI
- All matchings/alternatives display 36x36px product thumbnails.
- `match-thumb` / `prod-thumb` CSS classes.

## 2026-06-04: Bon Preu + Aldi scrapers

### Bon Preu / Esclat scraper
- `sources/bonpreu.py`: Next.js SPA with `__INITIAL_STATE__` SSR — no Playwright needed.
- Categories are flat dict in Redux state, leaf categories have 30 products each.
- 3,280 products inserted. Catalan language only (CA-ES, no ES translation).

### Aldi offers scraper
- `sources/aldi.py`: AEM SSR, but offers page loads products via JS (Playwright needed).
- 4 date anchors per week: lun (alimentación), mié (bazar/playa), vie (fin de semana), sáb (camping/XXL).
- Products extracted from `<a class="mod-article-tile__action">` href + `data-article` JSON + `.price__wrapper` / `.price__previous` / `.price__base`.
- 161 products. Thumbnails use AEM responsive images with `https://www.aldi.es` prefix.
- `--save-dom` flag saves rendered HTML to `sources/aldi_sample.html`.
- Brand extracted from `.mod-article-tile__brand` element.

### DB totals (end of day)
- 30,658 products, 67,849 prices across: mercadona (4,403), alimerka (7,201), alcampo (14,286), lidl (1,327), bonpreu (3,280), aldi (161).
- 1,017 matchings.

## 2026-06-04: Gadisline scraper (12k products)

### Investigation
- Gadisline uses Next.js + headless CMS with a custom catalog API at `catalog.gadisline.com/api/v3/catalog/`.
- Products are NOT in SSR (`__NEXT_DATA__` on HTML is empty). They load via POST requests.
- Key endpoints discovered:
  - `POST /api/v3/catalog/categories/search` — returns subcategories for a page
  - `POST /api/v3/catalog/products/search` — returns paginated products (50/page)
  - Product search requires `site-id` and `store-id` headers (set by page JS, not static)
- 10 top-level categories (alimentacion, frescos, congelado, lacteos, bebes, mascotas, bodega, limpieza, higiene, hogar)
- ~12,000 products total.

### Strategy
- Use Playwright to load homepage, intercept product API call to extract `site-id`/`store-id`.
- Then use `page.evaluate()` with fetch calls that include those headers.
- Reuse same Playwright session for all 10 categories (avoids re-auth).
- Deduplicate by `product_code` across categories (some products appear in multiple cats).

### Results
- 12,020 unique products inserted (5 had duplicates).
- All with prices, unit prices, thumbnails, source URLs.
- Products include: brand field, commercial description (ES/GL), variable weight items (price=null for bulk produce).
- No bot protection — API responds reliably to properly-headed requests.

### DB totals (end of day)
- 42,678 products, 79,869 prices across: alcampo (14,286), gadisline (12,020), alimerka (7,201), mercadona (4,403), bonpreu (3,280), lidl (1,327), aldi (161).

## 2026-06-05: Eroski + Familia Online scrapers

### Eroki scraper (`sources/eroski.py`)
- Platform: Apache Tapestry 5.6.2 on Google Cloud (v11.0.0.3).
- Products SSR in HTML — no JS needed for product extraction.
- All categories discovered via Playwright once (cached), then scraped with requests.
- 1,531 category URLs discovered (including parent cats with 0 products).
- Category depth: 1-4 levels. Real products only in `item-type-N` containers.
- Key data from `data-metrics` JSON attribute on `.product-title-link`: price, item_id, item_brand, item_name, category hierarchy.
- Unit price from `.quantity-text` (e.g., "1 KILO A 13,85 €").
- Images: `https://supermercado.eroski.es//images/{product_id}.jpg`.
- Pagination: `?pageNumber=N` (0-based). Binary search for last page. ~20 products/page.
- Retry logic with exponential backoff for Eroski timeout issues.
- DB upsert with `ON CONFLICT (source, external_id) DO UPDATE`.
- PostgreSQL 18.4 requires `CAST(captured_at AS date)` instead of `captured_at::date` in ON CONFLICT.
- ~4,113 products from ~101 categories in initial partial run.

### Familia scraper (`sources/familia.py`)
- Same platform as Eroski (Tapestry 5, v10.14.0.1), different BASE URL (`www.familiaonline.es`).
- Thin wrapper: sets env vars (`EROSKI_BASE`, `EROSKI_STORE`, `EROSKI_CACHE`) then calls `eroski.run()`.
- 785 category URLs discovered.
- Products have same data structure: `data-metrics` JSON, `quantity-text` for unit price, images.

### Platform comparison
- Eroski: supermercado.eroski.es, Tapestry v11.0.0.3, 1,531 cats
- Familia Online: www.familiaonline.es, Tapestry v10.14.0.1, 785 cats
- Both: `.product-item.big-item` + `.item-type-N` containers, `data-metrics` JSON, `?pageNumber=N` pagination.
- Both: No bot protection detected. Products SSR in HTML. Identical URL structure.
- Both: Occasional read timeouts (Eroski server load). Retry logic handles these.

## 2026-06-08: Bugfixes + Stats page

### Critical alimerka fixes
- `clean_old_prices()` never committed — `DELETE` ran but got rolled back on `conn.close()`.
  Fixed: added `conn.commit()` after delete in alimerka, lidl, and alcampo.
- `if up_str:` block was at module level (indentation 0) — never executed inside `_insert_product`.
  Fixed: moved inside the method.
- Added `--force` flag: `ON CONFLICT DO UPDATE` overwrites today's prices for testing.
- `/100ml` and `/100g` scaling: detected from `unit_price_str`, multiplies by 10 (e.g., `1,06€/100ml` → `10.6€/l`).

### Stats page
- `/api/stats` endpoint: totals (products, prices, images, brands, URLs, unit_price breakdown) + per-store breakdown with top-20 categories.
- New `Stats.svelte` page with stat cards and tables.
- NavBar button + Home card.

### UI improvements
- Search: default sort by €/kg ASC, NULLS LAST.
- Multi-select supermarket checkboxes (instead of single-select dropdown).
- Image preview: clickable thumbnail → full-screen overlay.
- Pagination: `/api/search` accepts `offset`, returns `total` count. "Load more" button.
- Logo branding: `logo.jpg` (NavBar circle, favicon) + `banner.jpg` (Home hero).

## 2026-06-09: Category filter + file reorganization + infrastructure

### Eroski category filter
- Added `ALLOWED_TOP_CATEGORIES` in `eroski_base.py`: 10 food/grocery top-level categories.
- 1,531 URLs → 930 kept, 601 filtered out (electronics, furniture, etc.).
- `sources/eroski_cleanup_nonfood.py`: removed 105,626 non-food Eroski products from DB.

### File reorganization
All scrapers moved to per-supermarket subdirectories:
```
sources/mercadona/scraper.py    sources/eroski/scraper.py
sources/alimerka/scraper.py     sources/familia/scraper.py
sources/alcampo/scraper.py      sources/lidl/{scraper,fyers,vision}.py
sources/bonpreu/scraper.py      sources/aldi/scraper.py
sources/gadisline/scraper.py    sources/masymas/{scraper,fyers,vision}.py
```
- `eroski_base.py` extracted from original `eroski.py`, uses `EROSKI_CACHE_DIR` env var.
- `sources/category.py`: shared `ensure()` helper for category upsert.
- All scrapers now populate `categories` table with proper hierarchy + `parent_id`.
- Products store `category_id` FK pointing to the correct leaf category.
- `/api/search` accepts optional `?category_id=<uuid>` filter.
- All 10 systemd `.service` files updated with new paths.

### Infrastructure
- Codeberg repo created: `git@codeberg.org:lokine/MisaeVision.git` (private backup).
- Domain purchased: `misaevision.com` via Njalla (15€/year, XMR).
- Cloudflare account set up with `misaevision.com`.
- Nameservers changed: Njalla → Cloudflare (`armando.ns.cloudflare.com`, `paige.ns.cloudflare.com`).
- Persistent tunnel created: `cloudflared tunnel create misaevision`.
- DNS record routed: `cloudflared tunnel route dns misaevision misaevision.com`.
- Config file: `~/.cloudflared/config.yml` with ingress rules.
- DNS propagation took ~30 min. Domain reachable at `https://misaevision.com`.
- Service installed: `sudo cloudflared service install` + `systemctl enable --now`.
- Cost estimate: ~50€/year electricity at 40W idle consumption.

## 2026-06-10: Shared unit_price module + scraper refactor

### Problem
- `extract_unit_price_from_name()` duplicated in 4 files (eroski_base.py, aldi, masymas, backfill)
- Eroski `parse_unit_price()` had a bug: `raw.replace(".", "").replace(",", ".")` mangled numbers like "1.50€" → 150.0
- Bon Preu stored `/100g` prices without normalizing to €/kg (0.50/100g stayed as 0.50 instead of 5.00/kg)
- Lidl had NO unit_price at all (copied raw price)
- Alcampo, Gadisline had no `products.unit` label
- No consistency across scrapers for `/100ml`, `/100g`, `/ud.` handling

### Solution: `sources/unit_price.py`
Shared module with all unit price logic, based on Alimerka's implementation:

- **`parse_web_unit_price(up_str)`**: Parses strings like "1,06 €/100ml" → returns 10.6 with label "l"
- **`extract_unit_price_from_name(name, price)`**: Name-based fallback
- **`parse_unit_label(name)`**: Extracts unit label (kg/l/ud./cápsulas/lavados/m)
- **`normalize_100g_value(value, label)`**: Converts /100g→kg, /100ml→l
- **`parse_quantity(name)`**: Extracts numeric quantity in kg/l from name
- Comprehensive UNIT_RE regex covering all known unit variants

### Files refactored
| File | Change |
|---|---|
| `sources/unit_price.py` | **NEW** — shared module |
| `sources/GUIDE.md` | **NEW** — scraper guide with anti-patterns |
| `sources/alimerka/scraper.py` | Removed 57 lines (UNIT_RE, parse_quantity, parse_unit_label), now imports from unit_price |
| `sources/eroski_base.py` | Removed duplicate extract_unit_price_from_name; fixed buggy parse_unit_price (used parse_web_unit_price instead) |
| `sources/aldi/scraper.py` | Removed duplicate functions; now imports from unit_price |
| `sources/masymas/scraper.py` | Removed duplicate extract_unit_price + parse_web_unit_price; now imports from unit_price |
| `sources/lidl/scraper.py` | **FIXED** — now uses extract_unit_price_from_name fallback + parse_unit_label. Added unit column to INSERT/UPDATE |
| `sources/bonpreu/scraper.py` | **FIXED** — uses normalize_100g_value to convert /100g→kg and /100ml→l. Added "fop.price.per.100.millilitres" mapping |
| `sources/alcampo/scraper.py` | **FIXED** — added name-based fallback when SSR unit_price is None; added parse_unit_label for unit column |
| `sources/gadisline/scraper.py` | **FIXED** — uses parse_unit_label(name) instead of empty unit string |
| `sources/backfill_unit_price.py` | Removed duplicate function; imports from unit_price instead |

### Verification
- All 10 files import and compile correctly
- Alimerka test scrape (24 products) confirmed correct unit_price values
- DB shows: toallitas → €0.02/ud. (correct), champú 800ml → €10.60/l (normalized from 1.06 €/100ml),
  cápsulas → €0.32/cápsula (correct)

### Masymas scraper fixes
- **HTML entities**: names like "Caf&eacute;" now properly unescaped to "Café"
- **Product page unit price**: when grid doesn't show unit price, fetches product detail page to extract from `conversion-factor` class
  - Handles all formats: "La unidad le sale a 0,32 €" → €0.32/ud., "100ml le salen a 0,66 €" → €6.60/l, "El litro le sale a 3,99 €" → €3.99/l
  - 354/395 Ofertas products now have unit_price (was 0)
- **Promotions**: extracts `promotiontitle` and `promotiondate` from grid HTML
- Fixed Spanish number parsing (`parse_spanish_number`) to handle thousands separators
## 2026-06-15 — Dual-repo split
- **Decision**: Split into public `MisaeVision` (app/frontend/docs) and private `MisaeVision-scrapers`
- **Why**: Scrapers are the app's core IP — supermarkets that see how they work can block them
- **How**: `git subtree split --prefix=sources/` preserved full scraper history in private repo. `git filter-repo --path sources/ --invert-paths` removed sources from public repo history
- **Result**: Public repo = 74 files. Private repo = 41 files (scrapers, libs, matchers)
- **Symlink NOT needed**: API only reads DB, no runtime dependency on scraper code
- **AI config**: public = free model (`deepseek-v4-flash-free`), private = paid model, `MisaeVision-global/` = paid (both)
- **SYSTEM.md deleted**: scraper internals moved to private GUIDE.md

(All historical entries above referencing `sources/` paths refer to the private MisaeVision-scrapers repo.)

## 2026-06-17 — LLM product matching + backend integration
- **LLM normalizer**: `matchers/llm_matcher.py` created in the public repo — normalizes 74,998 products into 21,353 canonical groups using DeepSeek V4 Flash via OpenRouter
- **Parallel execution**: 3 concurrent workers (ThreadPoolExecutor), BATCH_SIZE=1000, checkpoint every 5 batches
- **JSON output format**: model returns `[[idx, "group_name"], ...]` — parsed with regex fallback for markdown code fences
- **Cost**: ~$0.44 total for 79 batches (22-35K input tokens/batch)
- **Bugs fixed during development**: `APITimeoutError` instead of `Timeout`, JSON format validation, disabled OpenAI client auto-retries, removed non-existent free models
- **Backend integration**: `/api/matchings?method=llm` endpoint queries `product_matchings` table; `/api/products/{id}` and `/api/cart/optimize` fall back to LLM groups when legacy matching has no results; `/api/matchings/stats` shows LLM stats
- **Frontend**: "LLM" tab added to Matchings.svelte — no confidence slider/sort (not applicable to LLM groups)
- **Pre-existing bug fix**: `matchings` (legacy) table lacks `confidence` column — main.py now uses `NULL::float8 AS confidence` for that table
- **Stats bug fix**: LLM `total_products` was counting groups instead of products — fixed subquery to `SELECT COUNT(*) FROM product_matchings`
- **Pre-optimization commit**: `f4efc83` — first working run (BATCH_SIZE=500, 60 examples, no parallel)
- **This commit**: BATCH_SIZE=1000, N_WORKERS=3, 25 examples, JSON format, backend integration, frontend LLM tab, bug fixes

## 2026-06-18 — Rules matcher Phase 2 (→85.6%) + UI fixes

### Rules matcher progress
- Phase 2 rules matcher run: 3 log dirs created from checkpoint restarts, same run
- Coverage: 77% → 85.6% (315 rules, 60 categories, 2000+ rules generated total across phases)
- 8 more categories reached high coverage, let go from Phase 2
- Phase 2 at batch 31/41 (some categories still pending with few unassigned products)
- Some large categories (Hogar 2362, Limpieza 2212, Ocio 1074) still pending for rules

### Bug fixes
- **Group tree not collapsible during search**: `GroupTree.svelte` always expanded groups. Removed `allExpanded` override in `filteredGroup.children` rendering — groups expand/collapse individually now
- **Stats categories not collapsible**: `CategoryNode.svelte` had no toggle. Added local `expanded` state + click handler. `Stats.svelte` had `defaultOpen={true}` on CategoryNode — removed so categories start collapsed like the group tree

### Visual QA (browse skill)
- Confirmed search + group tree fully functional: categories collapsed by default, expand smoothly on click, sorting/price filter working
- Product detail page confirmed working: back nav, price history, recommended products, add to cart
- Cart page empty (items lost on SPA navigation — in-memory cart expected, but may need persistence)
- Full design evaluation conducted (see user query response for detailed observations)

## 2026-07-06 — Session: triage + TODO.md restructuring

### What happened during the week
- Scrapers ran 24/7 for ~1 week on the user's PC
- Alimerka and Mercadona have continuous price history. Alcampo has some. Others have none — may indicate timer/log issues (passed to paid session for investigation)
- User tested the app extensively and compiled a detailed bug report

### Tasks extracted and organized into TODO.md
Rewrote TODO.md from scratch (was a verbatim text dump). Now structured with:

- **P1 (3 bugs)**: category filter not working in search, space gets deleted in search input, search too strict (Coca-cola vs coca cola)
- **P2 (3 features)**: cart persistence (localStorage), visual feedback on add-to-cart, price format normalization
- **P3 (3 data/infra)**: price history dedup (only store when changed), Gadisline multi-pack unit_price bug, verify scraper historical coverage
- **P4 (3 matcher)**: refine groups (brand vs category, duplicates), tag system evaluation, LLM matcher optimization (deferred)
- **User tasks**: banner image optimization
- **Paid session tasks**: log review, timer verification, per-scraper historical investigation

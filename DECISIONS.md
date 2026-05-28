# Project Decisions

## 2026-05-22
- Documentation structure: CONTEXT.md defines AI-planning methodology
- Uses opencode as primary AI agent + GStack for planning/review
- Model: OpenRouter + DeepSeek V4 Pro via XMR→USDC bridge

## 2026-05-23
- AGENTS.md = compact handoff summary. Keep all .md compact, no AI slop.
- GStack skills loaded by agent on-demand via skill tool
- Caveman REJECTED — incompatible opencode plugin format, installer bug
- AI provider: OpenRouter + DeepSeek V4 Pro via XMR→USDC (final). Zero-retention paid tier.

## 2026-05-24: Architecture decisions

### Project scope: Global, community-driven, open source
- NOT a startup. No monetization, no ads. Pure open source.
- Android-first (F-Droid compatible). iOS later.
- Community maintains scrapers for their local supermarkets.

### Data strategy
- TEMPORARY DEPENDENCY: mariodi84 RapidAPI for seed data ($0/mo BASIC covers dev)
- FUTURE: own scrapers using supermarket public APIs (Mercadona Algolia, Alimerka Demandware, Carrefour VTEX)
- No commercial API dependencies long-term (not Pepesto)

### No fork exists — none suitable
- soysuper.com → private, closed source
- pepesto.com → paid API, not OS
- All OS projects are single-country, single-person, or dead. Architecture references only. See REFERENCE.md.

## 2026-05-26: Pre-implementation decisions

### Stack
- **Backend**: Python + FastAPI (user knows Python, all Spanish scrapers Python, async native)
- **Database**: PostgreSQL (concurrent writes, JSON columns, standard/boring choice)
- **Frontend**: PWA first (test concept fast) → Flutter later (F-Droid + multi-platform)
- **Infra**: Local PC + Cloudflare Tunnel (free, no fixed IP needed, Core Ultra 7 beats any cheap VPS)

### Content moderation
- NO user-uploaded images. Legal liability under EU DSA is too high. App uses supermarket API thumbnails only.
- User price submissions: rate-limited (10/day), trust-weighted, cross-referenced.
- User identity: phone number → SHA256 hash. No names, emails, or raw phone storage.

### MVP scope
- Build pipeline: RapidAPI → PostgreSQL → FastAPI API → PWA frontend
- Skip scraper adapter interface (premature generalization)
- Skip community features until app works
- Skip iOS until Android/PWA proves demand

### Language
- Agent responses in English (~30-40% token savings)
- User writes in Spanish
- Documentation stays in Spanish

## 2026-05-28

### Product matching strategy
- **NOT real-time LLM on client** (privacy concerns, latency, cost)
- Instead: a `matchings` table maintained periodically (weekly/monthly) by a server-side LLM
- Logic: group equivalent products across supermarkets, considering brand and unit size
- Price comparison: always show €/kg (or €/L, €/unit) as primary metric. Size-normalized prices are what matter for savings
- User flow: search "leche" → see multiple options (yogur de leche, chocolate con leche, brick 1L) → user selects their product → app shows cheapest match across all supermarkets
- The matchings table is maintained asynchronously: an LLM job runs once a week, reads all products, groups by similarity using embeddings or direct LLM classification
- No real-time dependencies. If matchings table is stale, fall back to keyword search

### Provider routing
- OpenRouter model `deepseek/deepseek-v4-flash:DeepInfra` to force DeepInfra provider (USA, zero-retention, $0.10/M input)
- Local config (`proyecto/opencode.jsonc`) overrides global (`~/.config/opencode/opencode.jsonc`)
- Two configs: global for user preferences, local for project settings

### Dia scraper deferred (Akamai Bot Manager)
- Dia uses Akamai Bot Manager (`_abck` + `bm_sz` cookies) blocking all API access
- Internal API: Vike SPA with microservices (`/api/v1/search-back`, `/api/v1/common-aggregator`, `/api/v2/home-back`)
- All endpoints protected — curl and Python requests get 404 even with session cookies
- Same situation as Carrefour (EmpathyX + Cloudflare Turnstile)
- **Decision**: defer until headed Chromium scraper strategy is developed, or B2B API key obtained

### Lidl scraper (limited)
- MyraCloud CDN — no bot protection, responds 200
- Vue 3 SPA, homepage SSR has ~9 Deal of the Day products embedded as HTML-escaped JSON
- Category pages (800KB+) load products via JS — API endpoint unknown
- **Decision**: scraper for homepage deals only (~9 products/day). Full catalogue requires further investigation

### Alcampo scraper (viable, deferred)
- AWS CloudFront — no bot protection detected
- Full SSR with `window.__INITIAL_STATE__` (414KB) containing Redux state with 348 categories
- React SPA, backend at `compraonline.alcampo.es`
- **Decision**: viable but extraction is complex. Defer until Mercadona + Alimerka + Lidl scrapers are stable

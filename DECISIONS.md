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
- Community maintains scrapers for their local supermarkets.

### Data strategy
- TEMPORARY DEPENDENCY: mariodi84 RapidAPI for seed data ($0/mo BASIC covers dev)
- FUTURE: own scrapers using supermarket public APIs (Mercadona Algolia, Alimerka Demandware, etc.)
- No commercial API dependencies long-term

### No fork exists — none suitable
- soysuper.com → private, closed source
- pepesto.com → paid API, not OS
- All OS projects are single-country, single-person, or dead.

## 2026-05-26: Pre-implementation decisions

### Stack
- **Backend**: Python + FastAPI
- **Database**: PostgreSQL
- **Frontend**: PWA first → Flutter later
- **Infra**: Local PC + Cloudflare Tunnel

### Content moderation
- NO user-uploaded images (EU DSA liability)
- User identity: phone number → SHA256 hash

### MVP scope
- Build pipeline: RapidAPI → PostgreSQL → FastAPI API → PWA frontend
- Skip scraper adapter interface (premature)
- Skip community features until app works

### Language
- Agent responses in English (~30-40% token savings). User writes in Spanish.
- Documentation stays in Spanish.

## 2026-05-28: Product matching + Dia/Carrefour/Lidl/Alcampo decisions

### Product matching strategy
- NOT real-time LLM on client. Instead: a `matchings` table maintained periodically by server-side LLM.
- Price comparison: always show €/kg as primary metric.

### Dia scraper deferred (Akamai Bot Manager)
- All endpoints return 404 even with session cookies. Deferred indefinitely.

### Lidl scraper (limited)
- Only ~9 homepage deals. Full catalogue requires JS rendering investigation.

### Alcampo scraper (viable, complex)
- AWS CloudFront, SSR with `__INITIAL_STATE__`. Viable but complex.

## 2026-06-01: Frontend + deployment decisions

### Frontend: Svelte 5 instead of Flutter/PWA
- **REJECTED**: Flutter (Google-controlled), app stores (gatekeepers), React/Angular (vendor lock)
- **CHOSEN**: Svelte 5 + Vite — MIT license, compiles to vanilla JS (no runtime), no corporate owner
- npm allowed for build step (supply chain risk accepted — this is not a crypto app)
- No app stores at all (not Google Play, not Apple, not even F-Droid)

### Infrastructure
- `cloudflared` installed (Apache 2.0 client)
- Quick Tunnel for development (`cloudflared tunnel --url http://localhost:8000`)
- Future: Njalla .xyz domain (XMR payment, ~15€/yr) when ready for permanent URL

### Lidl flyers: real images instead of screenshots
- Changed from Playwright screenshots to real imgproxy JPEG download
- 20× smaller files (4.7MB vs 95MB per flyer), better OCR quality
- Tokens per page dropped from 2675 to 1193 (55% reduction)

### Lidl vision: Qwen VL 8B
- First pass: 615 products from 3 flyers for $0.033 total
- Cost: ~$0.06/month for weekly flyers
- Default model: Qwen VL 8B (best OCR quality/price ratio)

### Provider: removed :DeepInfra suffix
- :DeepInfra was timing out on long responses
- Removed suffix so OpenRouter routes automatically

### API restructuring
- All endpoints moved under `/api/` prefix (e.g. `/api/search`)
- FastAPI serves frontend static files at `/*`
- Single port (8000), single process

### Sudo policy
- User does NOT provide sudo password to opencode
- Agent prints exact sudo commands, user runs them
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

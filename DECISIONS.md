# Project Decisions

## 2026-05-22
- Documentation structure: CONTEXT.md defines AI-planning methodology
- Uses opencode as primary AI agent + GStack for planning/review
- Model: OpenRouter + DeepSeek V4 Pro via XMR→USDC bridge

## 2026-05-23
### Documentation strategy
- AGENTS.md = compact handoff summary for future agent onboarding
- Keep all .md files very compact, no AI slop
### Skills
- GStack skills loaded by agent on-demand via skill tool
- No slash command skill loader exists in opencode
### Caveman REJECTED
- Incompatible opencode plugin format (ConfigInvalidError)
- Installer bug (references nonexistent file)
### AI provider strategy (FINAL)
- OpenRouter + DeepSeek V4 Pro via XMR→USDC bridge = ruta final
- DeepSeek V4 Flash = free tier (data may train), paid = zero-retention
### Privacy
- No models that retain data. DeepSeek V4 Flash (paid) via OpenRouter = zero-retention

## 2026-05-24: Architecture decisions
### Project scope: Global, community-driven, open source
- NOT a startup. No monetization, no ads. Pure open source.
- Android-first (F-Droid compatible). iOS later.
- Architecture must support any country — pluggable scraper adapters
- Community maintains scrapers for their local supermarkets

### Data sourcing strategy
- PRIMARY: Supermarket internal APIs (Mercadona's public API, Alimerka's Demandware API, Carrefour's VTEX API)
- SECONDARY: HTML scraping where no API exists
- TERTIARY: User-contributed data (with reputation/anti-abuse systems)
- NOT depending on commercial APIs (Pepesto) or individual-maintained APIs (RapidAPI)

### Existing projects: None to fork or build upon
- soysuper.com (private, ~2014) — closest concept but closed source
- pepesto.com (paid API) — commercial, not OS
- preciazo (⭐25) — Argentina-only, Rust+Svelte. Architecture reference only
- ratoneando-go (⭐51) — Argentina-only, Go. Architecture reference only
- mercapy (⭐7) — Mercadona-only Python lib. MIT license, useful as dependency
- cooko — Netherlands, very early stage (0 stars). Reference only

### Technical architecture approach
- Scraper adapters follow a common interface (one per supermarket per country)
- Backend: undecided (Go, Rust, or Python candidate — each has precedent in similar projects)
- Frontend: undecided (Android native / Flutter / PWA candidate)
- Database: undecided (SQLite plausible for self-hosted, PostgreSQL for server)
- Prices stored per-product per-store per-date (historical tracking)
- Privacy-first: hash-based user identity, no phone/email required
- Reputation system to be designed (prevents data poisoning without KYC)

### Open questions for next phase
- Adapter interface specification (what does a scraper plugin look like?)
- Data model for product matching across supermarkets (same product, different names)
- Handling price variations by region/store within same chain
- User reputation without phone/email
- Infrastructure: self-hosted? cloud? user's PC 24/7?
- iOS App Store compatibility with open-source + no-ads model
# Tasks

## Active

- **Research phase complete** — documented in HISTORY.md, DECISIONS.md, ARCHITECTURE.md

## Next phase: Architecture design

- [ ] Define scraper adapter interface (what does a plugin look like?)
- [ ] Design data model: products, prices, stores, categories, history
- [ ] Choose backend tech stack (Go / Rust / Python)
- [ ] Choose frontend tech stack (Android native / Flutter / PWA)
- [ ] Choose database (SQLite / PostgreSQL / hybrid)
- [ ] Plan infrastructure (self-hosted vs cloud vs hybrid)

## Next phase: Investigation

- [ ] Deep-dive Carrefour VTEX API (try to access API endpoints)
- [ ] Deep-dive Dia online store API
- [ ] Deep-dive Alcampo compraonline API
- [ ] Investigate Alimerka Demandware API pattern
- [ ] Try mariodi84's RapidAPI to evaluate data quality
- [ ] Research F-Droid publishing requirements
- [ ] Research iOS App Store compatibility with no-ads OS model

## Next phase: Anti-abuse & privacy

- [ ] Design user reputation system without phone/email
- [ ] Design data poisoning prevention
- [ ] Design rate limiting / abuse detection

## Backlog

- Set up CI/CD (GitHub Actions)
- Define contribution guidelines for scraper adapters
- Evaluate if self-hosting on user's PC is viable (24/7)
- Research reproducible build tooling (Guix? Nix?)
- Plan internationalization (i18n) from day one

## Done

- Initial repo setup with doc structure (2026-05-22)
- OpenCode + GStack + Playwright installed
- bun installed
- Provider research: OpenRouter + crypto payment verified
- Research phase completed: surveyed all existing OS projects, commercial alternatives, API availability
- Architecture decision: global pluggable-scraper design
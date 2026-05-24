# Project History

## 2026-05-22: Project bootstrap
- Created MisaeVision repo with documentation skeleton
- Installed opencode, bun, GStack (53 skills), Playwright Chromium
- Documented PC specs

## 2026-05-23: Tooling review + documentation
- Clarified GStack skills workflow in opencode
- Documented project documentation strategy
- Attempted Caveman install (REJECTED — incompatible format)
- Reviewed GStack skill docs
- Provider research + crypto payment research (XMR→USDC→OpenRouter confirmed)

## 2026-05-24 (latest)
- **Aggregate contributions tracked:**
  - vgvr0/supermarket-mercadona-scraper (⭐7) — Selenium scraper for Mercadona
  - jtayped/mercapy (⭐7, MIT) — Python lib using Mercadona's public API. Revealed API at tienda.mercadona.es with Algolia search, per-warehouse pricing
  - catdevnull/preciazo (⭐25) — Rust+Svelte supermarket price analysis for Argentina
  - matiasbontempo/ratoneando-go (⭐51, MIT) — Go API for supermarket price comparison in Argentina. Uses VTEX platform scraper
  - StephanSmak/cooko — Dutch supermarket OS components (React Native + FastAPI)
  - mariodi84 (Reddit) — Free RapidAPI covering 5 Spanish supermarkets (Mercadona, Carrefour, Dia, Alcampo, Condis), 32k products
- **Commercial alternatives surveyed:**
  - soysuper.com — Spanish aggregator (9 supers, 100k+ products, private, since ~2014)
  - pepesto.com — European paid API (27 chains, 13 countries, not OS)
- **Technical discoveries:**
  - Mercadona has public API at tienda.mercadona.es, uses Algolia (app ID: 7UZJKL1DJ0)
  - Alimerka uses Salesforce Commerce Cloud (Demandware) — structured API available
  - Carrefour likely uses VTEX platform (per ratoneando-go findings)
  - Supermarket prices vary by warehouse/region in most chains
- **Architecture decision:** Global pluggable-scraper design. Any country's supermarkets can be added via adapters, enabling community contributions worldwide
- **Research phase completed.** All findings documented in DECISIONS.md and ARCHITECTURE.md
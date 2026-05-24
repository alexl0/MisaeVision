# Project History

## 2026-05-22: Project bootstrap

- Created MisaeVision repo with documentation skeleton (CONTEXT.md, ARCHITECTURE.md, AGENTS.md, DECISIONS.md, HISTORY.md, README.md, TASKS.md)
- Installed opencode via pacman
- Created opencode.jsonc with instructions loading CONTEXT.md, ARCHITECTURE.md, DECISIONS.md
- Installed bun 1.3.14 via bun.sh
- Installed GStack (53 skills) from ~/projects/gstack via `./setup --host opencode`
- Installed Playwright Chromium + FFmpeg for browser skills
- Documented PC specs: Core Ultra 7 155H, RTX Ada 500 (4GB), 32GB RAM

## 2026-05-23: Tooling review + documentation

- Clarified how GStack skills work in opencode: agent discovers skills automatically, no user slash commands needed
- Discussed project documentation strategy: keep compact summaries in AGENTS.md for agent handoff
- Discussed GStack vs OpenClaw confusion (GStack supports many hosts; OpenClaw is a separate mobile gateway project)
- Attempted Caveman install via git clone. The opencode plugin format was incompatible: agent files caused `ConfigInvalidError` (wrong frontmatter format). Uninstalled. Installer also had a minor bug (references nonexistent file).
- Reviewed GStack skill docs (docs/skills.md) to understand office-hours, plan-ceo-review, plan-eng-review, etc.

## 2026-05-23 (continuation): Provider research + crypto payment research

- Investigated AI providers that accept crypto:
  - OpenRouter: solo USDC (ETH/Polygon/Base) via Coinbase Commerce. No XMR, no BTC directo.
  - DeepSeek direct API: cheapest pero requiere tarjeta, datos van a China, prohibida en varios países.
  - AIMLAPI.com: dice aceptar "300+ coins", pero política de datos no clara.
- Researched crypto on-ramps for OpenRouter:
  - Trocador.net: aggregador no-KYC (~0.2% fee), sin registro, soporta XMR, Tor .onion mirror.
  - ChangeNOW: swap directo no-KYC, semi-custodial, sin registro, 900+ coins.
- OpenCode Go descartado (requiere tarjeta de crédito).
- DeepSeek V4 Pro recomendado como sweet spot calidad/precio (~$67/mes para 8h/día).
- OpenRouter + bridge XMR→USDC via Trocador = ruta más privada y económica identificada.

## 2026-05-23 (latest): Crypto payment flow verified

- Verified XMR→USDCPOLYGON exists directo via SwapGate.io, ChangeNOW, y agregadores (Trocador)
- SwapGate.io explicita el par XMR→USDCPOLYGON, sin KYC, sin registro (swapgate.io/exchange-xmr-usdcpolygon)
- ChangeNOW: 1000+ coins, XMR→USDC, no-KYC hasta $20K/día, 5M+ clientes
- Trocador (agregador) compara rates entre partners y da el mejor precio
- Coinbase Commerce (OpenRouter) acepta USDC en ETH/Polygon/Base sin KYC — solo conectar wallet
- USDC en Polygon: gas ~$0.002/tx, settlement ~2 segundos (vs Ethereum $5-50/tx)
- USDC (Circle, auditado Big Four) vs USDT (Tether, menos transparente) — OpenRouter prefiere USDC
- DeepSeek V4 Pro via OpenRouter es sweet spot calidad/precio confirmado

## 2026-05-24: OpenRouter setup + first crypto payment

- Created OpenRouter account and API key
- Configured opencode to use OpenRouter (OPENAI_API_BASE, OPENAI_API_KEY en ~/.bashrc)
- Updated opencode.jsonc model to `deepseek/deepseek-v4-flash:free`
- Later changed to `deepseek/deepseek-v4-flash` (pago, zero-retention)
- Swapped XMR → USDC (Polygon) via Trocador ($20, ~2.4% fee)
- Paid OpenRouter via Coinbase Commerce ($5, ~4.8% fee = $4.76 crédito)
- Updated README.md with full setup instructions
- Documented model switching: Big Pickle / DS V4 Flash free / DS V4 Flash pago

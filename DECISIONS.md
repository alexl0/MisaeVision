# Project Decisions

## 2026-05-22

### Creation
- Documentation structure: CONTEXT.md defines AI-planning methodology (interview → initialization → persistent docs)
- Uses opencode as primary AI agent (open source, terminal)
- GStack for planning/review skills
- Model: Big Pickle (free, temporary) → migrate to Go ($10/mo, zero-retention) or Zen (pay-per-token)
- opencode.jsonc instructions load CONTEXT.md, ARCHITECTURE.md, DECISIONS.md

### Privacy
- No models that retain data. Big Pickle is temporary for testing.
- OpenCode Go preferred long-term (zero-retention policy)
- OpenCode open source, no code storage

## 2026-05-23

### Documentation strategy
- AGENTS.md = compact handoff summary for future agent onboarding (NOT empty boilerplate)
- Keep all .md files very compact, no AI slop
- Update files continuously as context evolves

### Skills
- GStack skills are loaded by agent on-demand, not as user slash commands
- No slash command skill loader exists in opencode (unlike Claude Code `/` commands)
- GStack supports multiple hosts (Claude Code, OpenCode, OpenClaw, Codex, etc.) as host targets; OpenClaw is a separate project, not part of GStack

### Caveman (REJECTED)
- Tried installing Caveman via git clone + manual copy. The repo's opencode plugin format is incompatible: its agent files caused `ConfigInvalidError` in opencode (wrong frontmatter format).
- Uninstalled. Revisit if Caveman publishes a working opencode installer, but not worth manual patching.
- Installer also had a bug (references nonexistent file caveman-compress.md).

### Tooling priorities
- Understand each tool before adopting
- Prefer minimal toolchain, no unnecessary dependencies

### AI provider strategy (FINAL 2026-05-23)
- **OpenRouter + DeepSeek V4 Pro** via XMR→USDC bridge = ruta final confirmada.
- OpenRouter acepta USDC via Coinbase Commerce (ETH/Polygon/Base). Solo necesitas wallet (MetaMask/Rabby).
- **USDC en Polygon** es la red recomendada: gas ~$0.002/tx vs Ethereum $5-50/tx.
- **USDC** (Circle, auditado Big Four) preferido sobre USDT (Tether, menos transparente).
- Puente XMR→USDC confirmado: Trocador (agregador), SwapGate (directo XMR→USDCPOLYGON), ChangeNOW.
- OpenCode Go descartado (requiere tarjeta de crédito).
- DeepSeek direct API descartada (no crypto, datos a China).
- AIMLAPI.com: no verificado. No es necesario investigar más — la ruta OpenRouter está confirmada.
- DeepSeek V4 Pro sweet spot: calidad ~Claude Sonnet 4 por ~7x menos precio (~$67/mes 8h/día).
- Big Pickle = temporal para testing.
- opencode permite switchear entre modelos via `model` en opencode.jsonc (no mid-conversación, sí entre sesiones).
- DeepSeek V4 Flash (free) = misma política que Big Pickle (datos pueden usarse para entrenar).
- DeepSeek V4 Flash (pago) = zero-retention vía OpenRouter. Recomendado si importa la privacidad.
- USDC en Polygon con Coinbase Commerce: ~4.8% fee de procesamiento. No escala con monto (% fijo).

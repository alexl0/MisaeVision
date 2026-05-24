# Agent Instructions

## Project state (2026-05-23)

MisaeVision is in planning phase. No code written yet. Toolchain is set up.

## Environment requirements

- **Must have** `OPENAI_API_BASE` and `OPENAI_API_KEY` in shell env (set in `~/.bashrc`)
- **Must use** `model: "deepseek/deepseek-v4-flash"` in opencode.jsonc
  - Switch back to free: `"model": "deepseek/deepseek-v4-flash:free"`
  - Switch back to Big Pickle: `"model": "opencode/big-pickle"`
- OpenRouter key is required for model access

## Toolchain

- **opencode** (AUR package) — main AI agent, run in terminal
- **GStack 53 skills** at ~/.config/opencode/skills/gstack-*/ — for planning, review, QA, etc.
- **bun 1.3.14** at ~/.bun/bin/bun — JS runtime (for GStack scripts, Playwright)
- **Playwright Chromium** — for GStack browser skills
- **Model**: Big Pickle (free tier, temporary) → OpenRouter + DeepSeek V4 Pro via crypto (XMR→USDC bridge via Trocador)
- **opencode.jsonc** at repo root: instructions = CONTEXT.md, ARCHITECTURE.md, DECISIONS.md

## GStack skills usage

GStack skills are loaded via the `skill` tool when needed. User does not invoke them directly. The agent decides which skill to load based on context.

Key skills for planning:
- `office-hours` — YC-style project definition (start here)
- `plan-ceo-review` — product strategy / scope thinking
- `plan-eng-review` — architecture + execution plan
- `plan-design-review` — UI/UX plan review

## PC specs

- Intel Core Ultra 7 155H
- NVIDIA RTX Ada 500 (4GB VRAM, 30W)
- 32GB DDR5 RAM
- Cannot run good local models (4GB VRAM insufficient)

## Key constraints & preferences

- User dislikes JS/Node ecosystem; prefers minimal dependencies
- Privacy-minded: no data-retaining models. OpenCode Go descartado (requiere tarjeta).
- AI provider: OpenRouter + DeepSeek V4 Pro via XMR→USDC bridge (Trocador, no-KYC)
- USDC en Polygon recomendado (gas ~$0.002) sobre Ethereum (~$5-50)
- Wants to understand every step before adopting tools
- Prefers compact documentation (no AI slop)
- Uses Spanish primarily for communication

## Crypto payment flow (verified)

XMR → Trocador (agregador, mejores rates) o directo SwapGate/ChangeNOW
    → USDC en Polygon → wallet MetaMask/Rabby
    → OpenRouter (Coinbase Commerce) → DeepSeek V4 Pro

Todo sin KYC, non-custodial. Fees totales: ~0.2% swap + gas Polygon ~$0.002.

## Workflow

1. User describes need in natural language
2. Agent loads appropriate skill or handles directly
3. Decisions recorded in DECISIONS.md
4. History recorded in HISTORY.md
5. All persistent reasoning in .md files, not chat

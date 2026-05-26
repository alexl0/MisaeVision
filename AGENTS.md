# Agent Instructions

## Project state (2026-05-26)

MisaeVision is an open-source supermarket price comparison app. Research phase complete. Backend development is the next step (Python + FastAPI + PostgreSQL on local PC behind Cloudflare Tunnel).

## Environment requirements

- `OPENAI_API_BASE` and `OPENAI_API_KEY` in shell env (set in `~/.bashrc`)
- Model in opencode.jsonc: `"model": "openrouter/deepseek/deepseek-v4-flash"`
  - Switch to free: `"model": "openrouter/deepseek/deepseek-v4-flash:free"`
- OpenRouter key required for model access

## Toolchain

- **opencode** (AUR package) — main AI agent
- **GStack skills** at ~/.config/opencode/skills/gstack-*/ — planning, review, QA
- **bun 1.3.14** at ~/.bun/bin/bun — JS runtime for GStack scripts
- **Playwright Chromium** — for GStack browser skills
- **opencode.jsonc** at repo root: instructions = CONTEXT.md, ARCHITECTURE.md, DECISIONS.md

## GStack skills

Skills loaded via `skill` tool when needed. Key skills:
- `office-hours` — project definition
- `plan-ceo-review` — strategy/scope
- `plan-eng-review` — architecture review
- `plan-design-review` — UI/UX plan review

## Hardware

- Intel Core Ultra 7 155H
- NVIDIA RTX Ada 500 (4GB VRAM, 30W)
- 32GB DDR5 RAM
- Multiple 5TB HDDs

## Key decisions

- **Language**: Agent responds in English (~30-40% token savings). User writes in Spanish.
- **Backend**: Python + FastAPI + PostgreSQL
- **Frontend**: PWA first, Flutter later
- **Infra**: PC local + Cloudflare Tunnel (free). VPS when scaling.
- **Data source**: mariodi84 RapidAPI for seed. Own scrapers later.
- **No user-uploaded images** to avoid legal/moderation liability
- **Privacy**: No phone/email. Hash-based user identity.
- **NO JS/Node** on the development machine (supply chain risk for crypto wallets)

## Workflow

1. User describes need in natural language
2. Agent loads appropriate skill or handles directly
3. Decisions recorded in DECISIONS.md
4. History recorded in HISTORY.md
5. All persistent reasoning in .md files, not chat

## Reference files

- REFERENCE.md — comprehensive catalog of all existing projects, APIs, and tools
- ARCHITECTURE.md — system design and data flow
- TASKS.md — current tasks and backlog

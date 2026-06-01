# Agent Instructions

## Project state (2026-06-01)

MisaeVision is an open-source supermarket price comparison app. 23,233 products across 4 supermarkets (Mercadona, Alimerka, Alcampo, Lidl) in PostgreSQL. Backend: Python + FastAPI. Frontend: Svelte 5 + Vite (static build served by FastAPI). Infrastructure: local Arch PC + Cloudflare Tunnel (`cloudflared` tunnel --url).

## Environment requirements

- `OPENAI_API_BASE` and `OPENAI_API_KEY` in shell env (set in `~/.bashrc`)
- Model in opencode.jsonc: `"model": "openrouter/deepseek/deepseek-v4-flash"`
- OpenRouter key required for model access

## Toolchain

- **opencode** (AUR package) — main AI agent
- **GStack skills** at ~/.config/opencode/skills/gstack-*/ — planning, review, QA
- **bun 1.3.14** at ~/.bun/bin/bun — JS runtime for GStack scripts
- **Playwright Chromium** — for GStack browser skills + Lidl flyers
- **opencode.jsonc** at repo root: instructions = CONTEXT.md, ARCHITECTURE.md, DECISIONS.md
- **npm** (v11, via system Node v26) — for Svelte frontend build only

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
- **Backend**: Python + FastAPI + PostgreSQL (port 5432)
- **Frontend**: Svelte 5 + Vite (MIT, compiles to vanilla JS, no runtime). Build step via npm but no framework runtime in production.
- **No app stores**: Not Google Play, not Apple App Store, not F-Droid. Zero gatekeepers.
- **Infra**: PC local + Cloudflare Tunnel (free, CGNAT bypass). cloudflared is Apache 2.0 open source.
- **Data source**: Own scrapers (Mercadona free API, Alimerka Demandware, Alcampo SSR, Lidl homepage + flyers). No commercial API dependencies.
- **No user-uploaded images** to avoid legal/moderation liability
- **Privacy**: No phone/email. Hash-based user identity.
- **npm allowed**: For frontend build step. Risk accepted (not a crypto wallet app).

## Workflow

1. User describes need in natural language
2. Agent loads appropriate skill or handles directly
3. Decisions recorded in DECISIONS.md
4. History recorded in HISTORY.md
5. All persistent reasoning in .md files, not chat

## How to run

```bash
# Backend
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000

# Frontend dev (separate terminal)
cd frontend && npm run dev

# Frontend build (for production)
cd frontend && npm run build

# Public access via tunnel
cloudflared tunnel --url http://localhost:8000
```

API is at `/api/*`. Frontend is served at `/` from `frontend/static/`.

## Reference files

- REFERENCE.md — comprehensive catalog of all existing projects, APIs, and tools
- ARCHITECTURE.md — system design and data flow
- TASKS.md — current tasks and backlog
- SETUP.md — complete setup guide from scratch
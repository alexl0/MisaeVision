# Agent Instructions

## Project state (2026-06-15)

MisaeVision is an **open-source** supermarket price comparison app. The codebase is split into two repos:

| Repo | Visibility | Contents | AI Model |
|------|-----------|----------|----------|
| `MisaeVision` | **Public** (Codeberg) | App (FastAPI), frontend (Svelte 5), DB schema, docs | FREE (`deepseek-v4-flash-free`) |
| `MisaeVision-scrapers` | **Private** (Codeberg) | Scrapers, matchers, shared libs | PAID (`deepseek-v4-flash`) |

This file describes the **public** repo. For scraper-related work, switch to the private repo or use the global config at `~/Projects/MisaeVision-global/`.

Backend: Python + FastAPI. Frontend: Svelte 5 + Vite (static build served by FastAPI). Infrastructure: local Arch PC + Cloudflare Tunnel.

~78,000 products across 10 supermarkets in PostgreSQL (port 5432).

## Environment requirements

- `OPENAI_API_BASE` and `OPENAI_API_KEY` in shell env (set in `~/.bashrc`)
- Model in opencode.jsonc: `"model": "openrouter/deepseek/deepseek-v4-flash-free"`
- OpenRouter key required for model access

## Toolchain

- **opencode** (AUR package) — main AI agent
- **GStack skills** at ~/.config/opencode/skills/gstack-*/ — planning, review, QA
- **bun 1.3.14** at ~/.bun/bin/bun — JS runtime for GStack scripts
- **Playwright Chromium** — for GStack browser skills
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
- **Data source**: Own scrapers in private repo. No commercial API dependencies.
- **No user-uploaded images** to avoid legal/moderation liability
- **Privacy**: No phone/email. Hash-based user identity.
- **npm allowed**: For frontend build step. Risk accepted (not a crypto wallet app).
- **Dual-repo split (2026-06-15)**: Scrapers moved to private repo to prevent supermarket detection/blocking

## Workflow

This session runs the **free** model (`opencode/big-pickle`) for the public repo.

### Dual-session workflow (2026-06-15)

The project uses two opencode sessions in parallel:

| Session | Directory | Model | Scope |
|---------|-----------|-------|-------|
| **Free** | `~/Projects/MisaeVision-global/MisaeVision/` | `big-pickle` (gratis) | Frontend, app, docs, systemd |
| **Paid** | `~/Projects/MisaeVision-global/MisaeVision-scrapers/` | `deepseek-v4-flash` (pago) | Scrapers, libs, matchers |

Coordination via `REQUESTS.md` at the public repo root:
- Paid session writes tasks there
- Free session reads them at startup, executes, marks `✅ done`

For work that needs context from both repos, use the paid session from the global root:
```bash
cd ~/Projects/MisaeVision-global
opencode
```
This uses the paid model and can access both repos (no opencode.jsonc needed — uses default config).

### Standard flow

1. User describes need in natural language
2. Agent loads appropriate skill or handles directly
3. Decisions recorded in DECISIONS.md
4. History recorded in HISTORY.md
5. All persistent reasoning in .md files, not chat

### Running from the global config (paid model)

```bash
cd ~/Projects/MisaeVision-global
opencode
```

This session (free) is the one running now from `MisaeVision/`.

## How to run

```bash
# Backend
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2

# Frontend dev (separate terminal)
cd frontend && npm run dev

# Frontend build (for production)
cd frontend && npm run build

# Public access via tunnel
cloudflared tunnel --url http://localhost:8000
```

API is at `/api/*`. Frontend is served at `/` from `frontend/static/`.

API only reads the database — no runtime dependency on scraper code.
Scrapers are run independently from the private `MisaeVision-scrapers` repo.

## Reference files

- REFERENCE.md — comprehensive catalog of all existing projects, APIs, and tools
- ARCHITECTURE.md — system design and data flow
- REQUESTS.md — coordination with the paid (scraper) session
- SETUP.md — complete setup guide from scratch (includes dual-repo setup)
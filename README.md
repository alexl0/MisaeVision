# MisaeVision

Vision AI project (details TBD — in planning phase).

## Status

**Planning** — toolchain setup, project definition pending.

## Stack

- OpenCode (primary AI agent)
- GStack (planning/review skills)
- OpenRouter + DeepSeek V4 Flash (default model)

## Setup

### Prerequisites

- opencode (AUR: `opencode`)
- bun >= 1.3.14 (`curl -fsSL https://bun.sh/install | bash`)
- GStack skills: `git clone https://github.com/anomalyco/gstack ~/projects/gstack && cd ~/projects/gstack && ./setup --host opencode`
- Playwright Chromium: `~/.bun/bin/bun x playwright install chromium`

### OpenRouter

1. Create account at [openrouter.ai](https://openrouter.ai)
2. Generate an API key at [openrouter.ai/settings/keys](https://openrouter.ai/settings/keys) (NOT a management key)
3. Add to `~/.bashrc`:
   ```bash
   export OPENAI_API_BASE=https://openrouter.ai/api/v1
   export OPENAI_API_KEY=sk-or-v1-your-key-here
   ```
4. `source ~/.bashrc`

### First run

```bash
cd /home/al/Projects/MisaeVision
opencode
```

## Docs

| File | Purpose |
|------|---------|
| CONTEXT.md | AI planning methodology |
| ARCHITECTURE.md | System design (empty) |
| AGENTS.md | Agent handoff instructions |
| DECISIONS.md | Engineering decisions |
| HISTORY.md | Project narrative |
| TASKS.md | Backlog & tasks |

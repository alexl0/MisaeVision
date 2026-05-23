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

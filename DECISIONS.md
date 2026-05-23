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

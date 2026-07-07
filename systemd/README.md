# Systemd Timer for Daily Scrapers

Single `--user` timer runs `run_all.py` which launches all 10 scrapers in parallel daily.

No root needed. Runs as your user (Playwright browsers in `~/.cache/` work).

## Setup

```bash
bash systemd/install.sh
systemctl --user daemon-reload
systemctl --user enable --now misaevision-daily.timer
```

## View logs

```bash
journalctl --user -u misaevision-daily.service -f           # live output
journalctl --user -u misaevision-daily.service -n 50        # last run
cat logs/$(date +%Y-%m-%d)*/summary.json | jq .             # per-scraper status
```

## Manual run

```bash
venv/bin/python3 run_all.py
venv/bin/python3 run_all.py --all       # all at once
venv/bin/python3 run_all.py --parallel 3
venv/bin/python3 run_all.py --only mercadona,eroski
```

## Files

- `template.service` — tracked in git, has `{{PLACEHOLDERS}}`
- `install.sh` — fills paths, copies to `~/.config/systemd/user/`
- `misaevision-daily.service` — generated, listed in `.gitignore`
- `misaevision-daily.timer` — runs daily at ~06:00 with 30min random delay

## If you move the repo

```bash
bash systemd/install.sh    # regenerates paths
systemctl --user daemon-reload
```
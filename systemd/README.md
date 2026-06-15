# Systemd Timer for Daily Scrapers

A single systemd timer runs `run_all.py` which launches all scrapers in parallel.

## Setup

```bash
bash systemd/install.sh
systemctl --user daemon-reload
systemctl --user enable --now misaevision-daily.timer
```

## View logs

```bash
# Systemd journal
journalctl --user -u misaevision-daily.service -f

# Scraper output (written by run_all.py)
cat logs/$(date +%Y-%m-%d)*.log
```

## Manual run

```bash
venv/bin/python3 run_all.py
venv/bin/python3 run_all.py --parallel 3   # max 3 at a time
venv/bin/python3 run_all.py --dry-run       # preview
```

## Files

- `template.service` — tracked in git, has `{{PLACEHOLDERS}}`
- `install.sh` — fills paths, copies to `~/.config/systemd/user/`
- `misaevision-daily.service` — generated, listed in `.gitignore`
- `misaevision-daily.timer` — runs daily at ~06:00 with 30min random delay
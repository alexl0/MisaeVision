# Systemd Timers for Daily Scrapers

These files configure automatic daily scraping via systemd --user timers.
Scrapers run from the private `MisaeVision-scrapers` repo.

## Portable Setup

```bash
# 1. Generate .service files with your local paths
bash systemd/install.sh

# 2. Reload and enable timers
systemctl --user daemon-reload
systemctl --user enable --now misaevision-mercadona.timer
# ... repeat for each timer you want active

# 3. View logs
journalctl --user -u misaevision-mercadona.service -f
```

The install script auto-detects:
- `MisaeVision-scrapers` repo as sibling of `MisaeVision`
- `venv/bin/python3` inside the public repo if it exists
- Falls back to system `python3`

Override with env vars:
```bash
MISAEVISION_SCRAPERS_DIR=/path/to/MisaeVision-scrapers \
MISAEVISION_VENV_PYTHON=/path/to/venv/bin/python3 \
bash systemd/install.sh
```

## Scrapers

| Timer | Schedule | Scraper |
|-------|----------|---------|
| `mercadona` | 06:00 (±30min) | `mercadona/scraper.py` |
| `alimerka` | 06:15 | `alimerka/scraper.py --daily` |
| `lidl` | 06:15 | `lidl/scraper.py` |
| `eroski` | 05:30 | `eroski/scraper.py` |
| `familia` | 05:45 | `familia/scraper.py` |
| `alcampo` | 06:30 | `alcampo/scraper.py` |
| `bonpreu` | 06:45 | `bonpreu/scraper.py` |
| `aldi` | 06:45 | `aldi/scraper.py` |
| `gadisline` | 06:45 | `gadisline/scraper.py` |
| `masymas` | 06:00 | `masymas/scraper.py` |

## Template + Generated Files

- `template.service` — tracked in git, has `{{PLACEHOLDERS}}`
- `install.sh` — reads template, fills paths, copies to `~/.config/systemd/user/`
- `misaevision-*.service` — generated, listed in `.gitignore`
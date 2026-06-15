# Systemd Timers for Daily Scrapers

These files configure automatic daily scraping via systemd --user timers.
Scrapers run from the private `MisaeVision-scrapers` repo.

## Setup

```bash
cp systemd/*.service systemd/*.timer ~/.config/systemd/user/

# Edit each .service file to update:
# - WorkingDirectory=/home/al/Projects/MisaeVision-global/MisaeVision-scrapers
# - ExecStart=/home/al/Projects/MisaeVision-global/MisaeVision-scrapers/venv/bin/python3 {supermarket}/scraper.py

systemctl --user daemon-reload
systemctl --user enable --now misaevision-mercadona.timer
# ... repeat for each timer
```

## Files

| Timer | Schedule | Scraper |
|-------|----------|---------|
| `mercadona` | 06:00 (±30min) | `mercadona/scraper.py` |
| `alimerka` | 06:15 | `alimerka/scraper.py --daily` |
| `lidl` | 06:15 | `lidl/scraper.py + flyers.py + vision.py` |
| `eroski` | 05:30 | `eroski/scraper.py` |
| `familia` | 05:45 | `familia/scraper.py` |
| `alcampo` | 06:30 | `alcampo/scraper.py --daily` |
| `bonpreu` | 06:45 | `bonpreu/scraper.py` |
| `aldi` | 06:45 | `aldi/scraper.py` |
| `gadisline` | 06:45 | `gadisline/scraper.py` |
| `masymas` | 06:00 | `masymas/scraper.py` |
| `cloudflared` | always-on | Cloudflare Tunnel service |

## Notes

- The service files reference absolute paths specific to this machine.
- The private repo must be cloned at the path specified in WorkingDirectory.
- Edit paths after copying to ~/.config/systemd/user/.
- View logs: `journalctl --user -u misaevision-{name}.service -f`
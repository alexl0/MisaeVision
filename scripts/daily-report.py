#!/usr/bin/env python3
"""Report of the latest nightly scrape (logs/<timestamp>/summary.json).

Usage:
  python3 scripts/daily-report.py                    # último run
  python3 scripts/daily-report.py logs/2026-11-04_000725
Exit code 1 if any scraper failed or timed out.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGS = ROOT / "logs"


def latest_run():
    if not LOGS.exists():
        return None
    runs = sorted((p for p in LOGS.iterdir()
                   if p.is_dir() and (p / "summary.json").exists()), reverse=True)
    return runs[0] if runs else None


def main():
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else latest_run()
    if not run or not (run / "summary.json").exists():
        print("No hay summary.json (run no terminada o sin logs).")
        return 0

    data = json.loads((run / "summary.json").read_text())
    scrapers = data.get("scrapers") or {}
    print(f"Run: {run.name} | duración {data.get('duration_str', '?')} | "
          f"inicio {data.get('started_at', '?')}")

    rows = sorted(scrapers.items(), key=lambda kv: (kv[1].get("status") != "ok",
                                                    -float(kv[1].get("duration_seconds") or 0)))
    print(f"\n{'scraper':12} {'estado':8} {'tiempo':>8} {'nuevos':>7} {'act.':>7} {'precios':>8}")
    for name, s in rows:
        print(f"{name:12} {s.get('status','?'):8} {s.get('duration_str',''):>8} "
              f"{str(s.get('products_inserted') or 0):>7} {str(s.get('products_updated') or 0):>7} "
              f"{str(s.get('prices_inserted') or 0):>8}")

    problems = [(n, s) for n, s in rows if s.get("status") != "ok"]
    print(f"\n{len(rows) - len(problems)}/{len(rows)} correctos")
    for name, s in problems:
        print(f"\n⚠️  {name} ({s.get('status')}):")
        for e in (s.get("errors") or [])[:5]:
            print(f"   - {str(e)[:160]}")
        tail = s.get("last_lines") or []
        for line in tail[-3:]:
            print(f"   | {line[:150]}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Run scrapers in parallel with live output and selective execution.

Usage:
  python3 run_all.py                          # all scrapers (default: 2 at a time)
  python3 run_all.py --all                    # all at once
  python3 run_all.py --only mercadona,lidl    # only these
  python3 run_all.py --skip aldi,bonpreu      # skip these
  python3 run_all.py --dry-run                # preview
  python3 run_all.py --force                  # --force on mercadona + alimerka

Logs written to logs/YYYY-MM-DD_HHMMSS.log.
"""

import argparse, datetime, json, os, select, subprocess, sys, threading, time
from pathlib import Path

REPO = Path(__file__).resolve().parent
SCRAPERS_DIR = REPO / "../MisaeVision-scrapers"
VENV_PYTHON = REPO / "venv" / "bin" / "python3"
LOG_DIR = REPO / "logs"

SCRAPERS = {
    "mercadona": {"cmd": ["mercadona/scraper.py"], "timeout": 900},
    "alimerka":  {"cmd": ["alimerka/scraper.py", "--all"], "timeout": 600},
    "lidl":      {"cmd": ["lidl/scraper.py"], "timeout": 600},
    "eroski":    {"cmd": ["eroski/scraper.py"], "timeout": 10800},
    "familia":   {"cmd": ["familia/scraper.py"], "timeout": 1800},
    "alcampo":   {"cmd": ["alcampo/scraper.py"], "timeout": 1800},
    "bonpreu":   {"cmd": ["bonpreu/scraper.py"], "timeout": 600},
    "aldi":      {"cmd": ["aldi/scraper.py"], "timeout": 600},
    "gadisline": {"cmd": ["gadisline/scraper.py"], "timeout": 900},
    "masymas":   {"cmd": ["masymas/scraper.py"], "timeout": 1800},
}


def read_stream(stream, name, log_lines):
    """Read lines from a subprocess stream and print them in real-time."""
    try:
        for line in iter(stream.readline, ""):
            line = line.rstrip("\n")
            log_lines.append(line)
            print(f"  [{name}] {line}")
    except:
        pass
    stream.close()


def run_scrapers(scraper_list, force=False, parallel=2):
    results = {}
    active = []
    log_lines = {s["name"]: [] for s in scraper_list}
    remaining = list(scraper_list)

    while remaining or active:
        while len(active) < parallel and remaining:
            s = remaining.pop(0)
            name = s["name"]
            cmd = [str(VENV_PYTHON)] + s["cmd"]
            if force and name in ("mercadona", "alimerka"):
                cmd.append("--force")

            print(f"\n>>> {name} empezando: {' '.join(cmd)}")
            p = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, cwd=str(SCRAPERS_DIR),
            )
            t_out = threading.Thread(target=read_stream, args=(p.stdout, name, log_lines[name]), daemon=True)
            t_err = threading.Thread(target=read_stream, args=(p.stderr, name, log_lines[name]), daemon=True)
            t_out.start()
            t_err.start()
            active.append({"name": name, "proc": p, "start": time.time(), "timeout": s.get("timeout", 1800)})

        for a in list(active):
            elapsed = time.time() - a["start"]
            if a["proc"].poll() is not None:
                active.remove(a)
                a["proc"].stdout.close()
                a["proc"].stderr.close()
                results[a["name"]] = {
                    "name": a["name"],
                    "status": "ok" if a["proc"].returncode == 0 else "fail",
                    "returncode": a["proc"].returncode,
                    "elapsed": round(elapsed, 1),
                }
                status = "✅" if results[a["name"]]["status"] == "ok" else "❌"
                print(f"\n<<< {a['name']} terminado {status} ({elapsed:.0f}s)\n")
            elif elapsed > a["timeout"]:
                a["proc"].kill()
                active.remove(a)
                results[a["name"]] = {
                    "name": a["name"],
                    "status": "timeout",
                    "elapsed": a["timeout"],
                }
                print(f"\n<<< {a['name']} TIMEOUT ({a['timeout']}s)\n")

        if not remaining and not active:
            break
        time.sleep(0.5)

    return results, log_lines


def main():
    parser = argparse.ArgumentParser(description="Run MisaeVision scrapers")
    parser.add_argument("--all", action="store_true", help="Run all scrapers at once")
    parser.add_argument("--only", help="Comma-separated list of scrapers to run")
    parser.add_argument("--skip", help="Comma-separated list of scrapers to skip")
    parser.add_argument("--force", action="store_true", help="--force on mercadona + alimerka")
    parser.add_argument("--dry-run", action="store_true", help="Show what would run")
    parser.add_argument("--parallel", type=int, default=0, help="Max parallel (0 = auto: 2)")
    args = parser.parse_args()

    if not SCRAPERS_DIR.exists():
        print(f"ERROR: Scrapers directory not found at {SCRAPERS_DIR}")
        sys.exit(1)
    if not VENV_PYTHON.exists():
        print(f"ERROR: venv python not found at {VENV_PYTHON}")
        sys.exit(1)

    # Filter scrapers
    names = list(SCRAPERS.keys())
    if args.only:
        selected = set(n.strip() for n in args.only.split(","))
        names = [n for n in names if n in selected]
    elif args.skip:
        skipped = set(n.strip() for n in args.skip.split(","))
        names = [n for n in names if n not in skipped]

    scraper_list = [{**SCRAPERS[n], "name": n} for n in names]

    if args.dry_run:
        print(f"Would run {len(scraper_list)} scrapers:")
        for s in scraper_list:
            cmd = [str(VENV_PYTHON)] + s["cmd"]
            if args.force and s["name"] in ("mercadona", "alimerka"):
                cmd.append("--force")
            print(f"  {s['name']:12s} {' '.join(cmd)}")
        return

    parallel = len(scraper_list) if args.all else (args.parallel or 2)
    LOG_DIR.mkdir(exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    log_file = LOG_DIR / f"{ts}.log"

    print(f"Running {len(scraper_list)} scrapers ({parallel} at a time)")
    print(f"Log: {log_file}\n")

    results, log_lines = run_scrapers(scraper_list, args.force, parallel)

    # Summary
    print(f"\n{'='*50}")
    print(f"{'Scraper':12s} {'Status':8s} {'Time':8s}")
    print(f"{'-'*30}")
    ok = 0
    for name in names:
        r = results.get(name, {"status": "not-run", "elapsed": 0})
        icon = "✅" if r["status"] == "ok" else ("❌" if r["status"] == "fail" else "⏰")
        elapsed = f"{r.get('elapsed', 0):>5.0f}s" if r.get("elapsed") else "  ?  "
        print(f"{name:12s} {icon:<8s} {elapsed}")
        if r["status"] == "ok":
            ok += 1
    print(f"{'-'*30}")
    print(f"{ok}/{len(names)} ok")

    # Save log
    log_data = {"timestamp": ts, "results": results, "log_lines": {n: ll for n, ll in log_lines.items()}}
    with open(log_file, "w") as f:
        json.dump(log_data, f, indent=2, ensure_ascii=False)
    print(f"\nLog: {log_file}")


if __name__ == "__main__":
    main()
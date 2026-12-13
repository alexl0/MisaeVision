#!/usr/bin/env python3
"""Run scrapers in parallel with per-scraper logs, JSON summary, and clean output.

Usage:
  python3 run_all.py                          # all scrapers (default: 2 at a time)
  python3 run_all.py --all                    # all at once
  python3 run_all.py --only mercadona,lidl    # only these
  python3 run_all.py --skip aldi,bonpreu      # skip these
  python3 run_all.py --dry-run                # preview
  python3 run_all.py --force                  # --force on mercadona + alimerka

Output:
  logs/YYYY-MM-DD/
    summary.json          ← structured data for each scraper
    NAME.log              ← full output per scraper
"""

import argparse, datetime, json, os, re, subprocess, sys, threading, time
from pathlib import Path

REPO = Path(__file__).resolve().parent
SCRAPERS_DIR = REPO / "../MisaeVision-scrapers"
VENV_PYTHON = REPO / "venv" / "bin" / "python3"
LOG_DIR = REPO / "logs"

SCRAPERS = {
    "mercadona": {"cmd": ["mercadona/scraper.py"], "timeout": 2400},
    "consum":    {"cmd": ["consum/scraper.py"], "timeout": 900},
    "froiz":     {"cmd": ["froiz/scraper.py"], "timeout": 900},
    "spar":      {"cmd": ["spar/scraper.py"], "timeout": 600},
    "ahorramas": {"cmd": ["ahorramas/scraper.py"], "timeout": 1200},
    "bm":        {"cmd": ["bm/scraper.py"], "timeout": 1200},
    "hiperdino": {"cmd": ["hiperdino/scraper.py"], "timeout": 1800},
    "alimerka":  {"cmd": ["alimerka/scraper.py", "--all"], "timeout": 600},
    "lidl":      {"cmd": ["lidl/scraper.py"], "timeout": 600},
    "lidl_flyers": {"cmd": ["lidl/flyers.py", "--daily"], "timeout": 900},
    "lidl_vision": {"cmd": ["lidl/vision.py", "--daily"], "timeout": 5400},
    "eroski":    {"cmd": ["eroski/scraper.py", "--max-runtime", "10800"], "timeout": 14400},
    "familia":   {"cmd": ["familia/scraper.py", "--max-runtime", "4800"], "timeout": 6000},
    "alcampo":   {"cmd": ["alcampo/scraper.py"], "timeout": 1800, "waf": True},
    "bonpreu":   {"cmd": ["bonpreu/scraper.py"], "timeout": 600, "waf": True},
    "aldi":      {"cmd": ["aldi/scraper.py"], "timeout": 600},
    "gadisline": {"cmd": ["gadisline/scraper.py"], "timeout": 900},
    "masymas":   {"cmd": ["masymas/scraper.py"], "timeout": 7200},
}

STATS_RE = re.compile(r'Done[.:]?\s*(?:(\d+)\s+products?)?[,\s]*?(?:(\d+)\s+prices?)?', re.IGNORECASE)
STATS_LINE_RE = re.compile(r'^__STATS__\s+(.*)')


class LineBuffer:
    def __init__(self, max_lines=50):
        self.max_lines = max_lines
        self.lines = []
        self.lock = threading.Lock()

    def append(self, line):
        with self.lock:
            self.lines.append(line)
            if len(self.lines) > self.max_lines:
                self.lines.pop(0)

    def get_last(self, n=5):
        with self.lock:
            return list(self.lines[-n:]) if self.lines else []

    def all(self):
        with self.lock:
            return list(self.lines)


def read_stream(stream, name, buf, log_fh, stats_target):
    for line in iter(stream.readline, ""):
        line = line.rstrip("\n")
        buf.append(line)
        if log_fh:
            log_fh.write(line + "\n")
            log_fh.flush()
        if line.startswith("__STATS__ "):
            try:
                parsed = json.loads(line[10:])
                stats_target.clear()
                stats_target.update(parsed)
            except json.JSONDecodeError:
                pass
    stream.close()


def parse_stats(lines):
    for line in lines:
        m = STATS_RE.search(line)
        if m:
            g = m.groups()
            if g[0] and g[1]:
                return {"products_inserted": int(g[0]), "prices_inserted": int(g[1])}
    return {}


def fmt_dur(seconds):
    if seconds < 60:
        return f"{seconds:.0f}s"
    elif seconds < 3600:
        return f"{seconds/60:.0f}m {seconds%60:.0f}s"
    else:
        return f"{seconds/3600:.1f}h"


def run_scrapers(scraper_list, force, parallel, log_subdir):
    results = {}
    active = []
    remaining = list(scraper_list)
    started_at = time.time()
    last_status_time = 0
    log_files = {}

    while remaining or active:
        now = time.time()

        while len(active) < parallel and remaining:
            s = remaining.pop(0)
            name = s["name"]
            cmd = [str(VENV_PYTHON)] + s["cmd"]
            if force and name in ("mercadona", "alimerka"):
                cmd.append("--force")
            if s.get("waf"):
                cmd += ["--wait",
                        "--max-runtime", str(s.get("waf_runtime", 32400)),
                        "--max-requests", str(s.get("waf_max_requests", 0))]

            log_path = log_subdir / f"{name}.log"
            log_fh = open(log_path, "w", encoding="utf-8")
            log_files[name] = log_path
            log_fh.write(f"=== {name} started at {datetime.datetime.now().isoformat()} ===\n\n")

            print(f">>> {name} empezando")
            sys.stdout.flush()

            p = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, cwd=str(SCRAPERS_DIR),
                env={**os.environ, "PYTHONUNBUFFERED": "1"},
            )
            buf = LineBuffer()
            stats_target = {}
            t_out = threading.Thread(target=read_stream, args=(p.stdout, name, buf, log_fh, stats_target), daemon=True)
            t_err = threading.Thread(target=read_stream, args=(p.stderr, name, buf, log_fh, stats_target), daemon=True)
            t_out.start()
            t_err.start()
            active.append({"name": name, "proc": p, "start": now, "timeout": s.get("timeout", 1800), "buf": buf, "log_fh": log_fh, "log_path": log_path, "stats": stats_target})

        for a in list(active):
            elapsed = now - a["start"]
            if a["proc"].poll() is not None:
                active.remove(a)
                a["proc"].stdout.close()
                a["proc"].stderr.close()
                a["log_fh"].close()

                status = "ok" if a["proc"].returncode == 0 else "error"
                last_lines = a["buf"].get_last(5)
                stats = a["stats"] if a["stats"] else parse_stats(last_lines)
                errors = list(a["stats"].get("errors", [])) if a["stats"] else []
                if not errors:
                    for ll in last_lines:
                        if re.search(r'ERROR|Error|error|Traceback|FAILED', ll):
                            errors.append(ll.strip()[:120])
                results[a["name"]] = {
                    "status": status,
                    "returncode": a["proc"].returncode,
                    "duration_seconds": round(elapsed, 1),
                    "duration_str": fmt_dur(elapsed),
                    "errors": errors,
                    "last_lines": last_lines,
                    "log_file": str(a["log_path"].relative_to(LOG_DIR)),
                    **stats,
                }
                icon = "✅" if status == "ok" else "❌"
                print(f"<<< {a['name']} terminado {icon} ({fmt_dur(elapsed)})")
                sys.stdout.flush()

            elif elapsed > a["timeout"]:
                a["proc"].kill()
                active.remove(a)
                a["log_fh"].close()

                last_lines = a["buf"].get_last(5)
                results[a["name"]] = {
                    "status": "timeout",
                    "returncode": -1,
                    "duration_seconds": round(a["timeout"], 1),
                    "duration_str": fmt_dur(a["timeout"]),
                    "errors": [f"timeout after {a['timeout']}s"],
                    "last_lines": last_lines,
                    "log_file": str(a["log_path"].relative_to(LOG_DIR)),
                }
                print(f"<<< {a['name']} TIMEOUT ({a['timeout']}s)")
                sys.stdout.flush()

        if now - last_status_time > 30 and active:
            last_status_time = now
            parts = []
            for a in active:
                e = now - a["start"]
                last = a["buf"].get_last(1)
                prog = last[0][:70] if last else ""
                parts.append(f"{a['name']} [{fmt_dur(e)}] {prog}")
            print(f"  ▶ {' | '.join(parts)}")
            sys.stdout.flush()

        if not remaining and not active:
            break
        time.sleep(0.5)

    return results


def main():
    parser = argparse.ArgumentParser(description="Run MisaeVision scrapers")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--only", help="Comma-separated list")
    parser.add_argument("--skip", help="Comma-separated list")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--parallel", type=int, default=0, help="Max parallel (0 = 2)")
    parser.add_argument("--waf-runtime", type=int, default=32400,
                        help="Max seconds for WAF scrapers (default 32400 = 9h)")
    parser.add_argument("--waf-max-requests", type=int, default=0,
                        help="Max requests for WAF scrapers (0 = unlimited)")
    args = parser.parse_args()

    if not SCRAPERS_DIR.exists():
        print(f"ERROR: Scrapers directory not found at {SCRAPERS_DIR}")
        sys.exit(1)
    if not VENV_PYTHON.exists():
        print(f"ERROR: venv python not found at {VENV_PYTHON}")
        sys.exit(1)

    names = list(SCRAPERS.keys())
    if args.only:
        selected = set(n.strip() for n in args.only.split(","))
        names = [n for n in names if n in selected]
    elif args.skip:
        skipped = set(n.strip() for n in args.skip.split(","))
        names = [n for n in names if n not in skipped]

    scraper_list = [{**SCRAPERS[n], "name": n} for n in names]

    # WAF scrapers are long-running (they wait through blocks): give them their
    # own runtime/timeout and run them last so the fast scrapers finish first.
    for s in scraper_list:
        if s.get("waf"):
            s["waf_runtime"] = args.waf_runtime
            s["waf_max_requests"] = args.waf_max_requests
            s["timeout"] = args.waf_runtime + 600
    scraper_list.sort(key=lambda s: 1 if s.get("waf") else 0)

    if args.dry_run:
        print(f"Would run {len(scraper_list)} scrapers:")
        for s in scraper_list:
            cmd = [str(VENV_PYTHON)] + s["cmd"]
            if args.force and s["name"] in ("mercadona", "alimerka"):
                cmd.append("--force")
            if s.get("waf"):
                cmd += ["--wait", "--max-runtime", str(args.waf_runtime),
                        "--max-requests", str(args.waf_max_requests)]
            print(f"  {s['name']:12s} {' '.join(cmd)}")
        return

    parallel = len(scraper_list) if args.all else (args.parallel or 2)

    date_str = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    log_subdir = LOG_DIR / date_str
    log_subdir.mkdir(parents=True, exist_ok=True)

    now = datetime.datetime.now(datetime.timezone.utc)
    started_at = now.isoformat()

    print(f"Ejecutando {len(scraper_list)} scrapers ({parallel} en paralelo)")
    print(f"Logs: {log_subdir}/\n")

    results = run_scrapers(scraper_list, args.force, parallel, log_subdir)

    finished_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    total_dur = sum(r.get("duration_seconds", 0) for r in results.values())

    ok_count = sum(1 for r in results.values() if r["status"] == "ok")
    err_count = sum(1 for r in results.values() if r["status"] == "error")
    timeout_count = sum(1 for r in results.values() if r["status"] == "timeout")

    summary = {
        "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_seconds": round(time.time() - (now.timestamp()), 1),
        "duration_str": fmt_dur(time.time() - (now.timestamp())),
        "scrapers": results,
        "summary": {
            "ok": ok_count,
            "error": err_count,
            "timeout": timeout_count,
            "total": len(names),
            "status": "ok" if err_count + timeout_count == 0 else "parcial",
            "total_duration_seconds": total_dur,
            "total_duration_str": fmt_dur(total_dur),
        },
    }

    json_path = log_subdir / "summary.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"\n{'='*50}")
    print(f"{'Scraper':12s} {'Status':8s} {'Time':12s}")
    print(f"{'-'*34}")
    for name in names:
        r = results.get(name, {"status": "not-run", "duration_str": "?"})
        icon = "✅" if r["status"] == "ok" else ("❌" if r["status"] == "error" else "⏰")
        if r["status"] == "not-run":
            icon = "—"
        print(f"{name:12s} {icon:<8s} {r.get('duration_str', '?'):>8s}")
    print(f"{'-'*34}")
    status_icon = "✅" if summary["summary"]["status"] == "ok" else "⚠️"
    print(f"{status_icon} {ok_count}/{len(names)} correctos ({err_count} errores, {timeout_count} timeouts)")
    print(f"\nResumen JSON: {json_path}")
    print(f"Ver todo:      cat {json_path}")

    if not args.dry_run:
        post_steps = []
        align = SCRAPERS_DIR / "_backfill" / "align_units.py"
        if align.exists():
            post_steps.append(("alinear unidades",
                               [str(VENV_PYTHON), str(align), "--apply"]))
        post_steps += [
            ("clasificar comida", [str(VENV_PYTHON), str(REPO / "scripts/classify_food.py"), "--apply"]),
            ("refrescar ofertas", [str(VENV_PYTHON), str(REPO / "scripts/build_offers.py")]),
            ("compra del mes", [str(VENV_PYTHON), str(REPO / "scripts/build_basket.py")]),
            ("informe calidad", [str(VENV_PYTHON), str(REPO / "scripts/quality_report.py")]),
        ]
        for label, cmd in post_steps:
            print(f">>> post: {label}")
            try:
                subprocess.run(cmd, cwd=str(REPO), timeout=900)
            except Exception as e:
                print(f"post {label}: {e}")


if __name__ == "__main__":
    main()

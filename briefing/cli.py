"""Command line.

  python -m briefing run morning|evening|agenda|weekly|flash [--mode test|now|scheduled]
  python -m briefing check <job>        (would a scheduled run proceed right now?)
  python -m briefing data <job>         (only collect data into work/, no Claude)
  python -m briefing crons              (print the cron lines matching settings.yaml)
  python -m briefing check-tickers      (test all ticker symbols)
  python -m briefing cover              (re-create assets/cover.png)
  python -m briefing telegram-test      (send a short test message)
"""
from __future__ import annotations

import argparse
import sys
from datetime import date, datetime, timezone

from . import pipeline
from .config import JOBS, WORK_DIR, env, log, set_output, settings, tz, write_json


def _default_mode() -> str:
    if env("EVENT_NAME") == "schedule":
        return "scheduled"
    return env("BRIEFING_MODE") or "test"


def cmd_run(job: str, mode: str) -> int:
    ok, reason = pipeline.check(job, mode)
    log(f"{job} [{mode}]: {'proceed' if ok else 'skip'} – {reason}")
    if not ok:
        return 0
    WORK_DIR.mkdir(exist_ok=True)
    pipeline.RUNNERS[job](mode)
    return 0


def cmd_check(job: str, mode: str) -> int:
    ok, reason = pipeline.check(job, mode)
    log(f"{job} [{mode}]: {'proceed' if ok else 'skip'} – {reason}")
    set_output("proceed", "true" if ok else "false")
    return 0


def cmd_data(job: str) -> int:
    from . import econ_calendar
    from .config import today_local, next_weekday_range
    WORK_DIR.mkdir(exist_ok=True)
    if job in ("morning", "evening"):
        pipeline._podcast_context(job)
    elif job == "weekly":
        s, e = next_weekday_range(today_local())
        write_json(WORK_DIR / "calendar.json", econ_calendar.collect(s, e))
    else:
        d = today_local()
        write_json(WORK_DIR / "calendar.json", econ_calendar.collect(d, d))
    log(f"data written to {WORK_DIR}")
    return 0


def cmd_crons() -> int:
    """Cron lines in UTC for winter (CET) and summer (CEST)."""
    days = {"mon-fri": "1-5", "sun": "0", "sat": "6", "mon-sun": "*"}
    for job, cfg in settings()["schedule"].items():
        print(f"# {job}")
        for season, ref in (("winter", datetime(2027, 1, 15, 12)), ("summer", datetime(2027, 7, 15, 12))):
            off = int(ref.replace(tzinfo=tz()).utcoffset().total_seconds() // 3600)
            for slot in cfg["slots"]:
                h, m = (int(x) for x in slot.split(":"))
                print(f"    - cron: '{m} {(h - off) % 24} * * {days.get(cfg['days'], cfg['days'])}'"
                      f"   # {slot} Swiss time ({season})")
    return 0


def cmd_telegram_test() -> int:
    from . import telegram
    telegram.send("<b>Market briefing bot</b>\n- Connection works.\n- All times Swiss time.")
    return 0


def main() -> None:
    p = argparse.ArgumentParser(prog="briefing")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("run", "check"):
        sp = sub.add_parser(name)
        sp.add_argument("job", choices=JOBS)
        sp.add_argument("--mode", choices=("scheduled", "now", "test"), default=None)
    sp = sub.add_parser("data")
    sp.add_argument("job", choices=JOBS)
    sub.add_parser("crons")
    sub.add_parser("check-tickers")
    sub.add_parser("cover")
    sub.add_parser("telegram-test")
    a = p.parse_args()

    if a.cmd == "run":
        sys.exit(cmd_run(a.job, a.mode or _default_mode()))
    if a.cmd == "check":
        sys.exit(cmd_check(a.job, a.mode or _default_mode()))
    if a.cmd == "data":
        sys.exit(cmd_data(a.job))
    if a.cmd == "crons":
        sys.exit(cmd_crons())
    if a.cmd == "check-tickers":
        from . import market_data
        market_data.check_tickers()
        return
    if a.cmd == "cover":
        from . import cover
        print(cover.make())
        return
    if a.cmd == "telegram-test":
        sys.exit(cmd_telegram_test())

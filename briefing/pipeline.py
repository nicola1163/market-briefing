"""The four outputs (plus the 07:15 earnings flash) and the scheduling guards.

Modes
  scheduled : started by cron. Checks: schedules enabled, correct time slot (summer/winter),
              SIX holiday, already delivered today. Waits until publish time.
  now       : manual real run. No checks, no waiting. Replaces today's episode if it exists.
  test      : manual test. No checks, no waiting. Episodes are marked TEST and removed
              automatically with the next real episode. Telegram messages start with [TEST].
Local runs (outside GitHub) never publish anything; files go to ./out/.
"""
from __future__ import annotations

import html
import json
import re
import time
from datetime import date, datetime, timedelta, timezone

from . import (calendar_six, claude_runner, econ_calendar, feed, github_api, market_data,
               news, telegram, tts)
from .config import (OUT_DIR, WORK_DIR, env, is_ci, local_dt, log, now_local, set_output,
                     settings, step_summary, today_local, tz, write_json, day_matches,
                     next_weekday_range, markets, load_yaml)

DISCLAIMER = "For information only. Not investment advice. Figures from public sources, may be delayed."


class Skip(Exception):
    """Raised when a run should end quietly (nothing to do)."""


# =====================================================================  guards
def cron_to_local_slot(cron: str, ref: datetime) -> str | None:
    """Translate a cron string like '10 5 * * 1-5' (UTC) into local HH:MM for the day of ref."""
    try:
        minute, hour = cron.split()[:2]
        utc = datetime(ref.year, ref.month, ref.day, int(hour), int(minute), tzinfo=timezone.utc)
        return utc.astimezone(tz()).strftime("%H:%M")
    except Exception:
        return None


def marker_name(job: str, d: date) -> str:
    return f"{job}/{d.isoformat()}"


def check(job: str, mode: str) -> tuple[bool, str]:
    """Decide whether a run should proceed. Returns (proceed, reason)."""
    cfg = settings()["schedule"][job]
    now = now_local()
    if job == "flash" and not settings().get("flash", {}).get("enabled", True):
        return False, "earnings flash disabled in settings.yaml"
    if mode != "scheduled":
        if job == "flash" and not flash_candidates(now.date()) and not settings()["flash"].get("always_check"):
            if mode == "now":
                return False, "no SMI/SMIM earnings expected today"
        return True, f"manual run ({mode})"

    if (env("SCHEDULE_ENABLED") or "").lower() != "true":
        return False, "schedules not activated yet (repository variable SCHEDULE_ENABLED is not 'true')"
    cron = env("EVENT_SCHEDULE")
    if cron:
        slot = cron_to_local_slot(cron, now.astimezone(timezone.utc))
        if slot not in cfg["slots"]:
            return False, f"cron '{cron}' = {slot} local time, not a slot for this season (ok, the other cron line handles it)"
    if not day_matches(cfg["days"], now.date()):
        return False, "not a scheduled day"
    holiday = calendar_six.six_holiday_name(now.date())
    if holiday and job in ("morning", "evening", "flash"):
        return False, f"SIX holiday ({holiday}): no podcast"
    if github_api.available() and github_api.marker_exists(marker_name(job, now.date())):
        return False, "already delivered today (a parallel or earlier run did it)"
    if job == "flash" and not settings()["flash"].get("always_check") and not flash_candidates(now.date()):
        return False, "no SMI/SMIM earnings expected today"
    return True, "scheduled run"


def wait_until(job: str, mode: str, lead_seconds: int = 0) -> None:
    pub = settings()["schedule"][job].get("publish_at")
    if mode != "scheduled" or not pub:
        return
    target = local_dt(now_local().date(), pub) - timedelta(seconds=lead_seconds)
    secs = (target - now_local()).total_seconds()
    if secs > 0:
        secs = min(secs, 90 * 60)
        log(f"ready early – waiting {secs / 60:.1f} min until {target.strftime('%H:%M:%S')}")
        time.sleep(secs)


def mark_done(job: str, mode: str) -> None:
    if mode != "test" and github_api.available():
        github_api.create_marker(marker_name(job, today_local()))
        github_api.prune_markers()


# =====================================================================  podcast
def _podcast_context(job: str) -> dict:
    today = today_local()
    market = market_data.collect()
    write_json(WORK_DIR / "market.json", market)
    write_json(WORK_DIR / "news.json", news.collect(job, market_data.notable_tickers(market)))
    end = calendar_six.next_six_trading_day(today) if job == "evening" else today
    write_json(WORK_DIR / "calendar.json", econ_calendar.collect(today, end))
    return market


def _replacements(job: str, extra: dict | None = None) -> dict:
    s = settings()
    now = now_local()
    r = {
        "TODAY": now.strftime("%A, %d %B %Y"),
        "DATE_ISO": now.date().isoformat(),
        "NOW": now.strftime("%H:%M"),
        "WORDS_MIN": s["podcast"]["words_min"],
        "WORDS_MAX": s["podcast"]["words_max"],
        "PUBLISH_AT": s["schedule"][job].get("publish_at") or "now",
        "SIX_STATUS": calendar_six.six_holiday_name(now.date()) or "open (normal trading day)",
    }
    r.update(extra or {})
    return r


def _load_episode() -> dict:
    ep = json.loads((WORK_DIR / "episode.json").read_text(encoding="utf-8"))
    for key in ("headline", "summary", "script", "talking_points", "sources"):
        if key not in ep:
            raise ValueError(f"episode.json is missing '{key}'")
    return ep


def _audit_numbers(script: str) -> list[str]:
    """Numbers in the script that do not appear in the collected data files (for a manual check)."""
    corpus = ""
    for f in ("market.json", "news.json", "calendar.json", "research_notes.md"):
        p = WORK_DIR / f
        if p.exists():
            corpus += p.read_text(encoding="utf-8")
    known = set(re.findall(r"\d+(?:\.\d+)?", corpus.replace(",", "")))
    expanded = set(known)
    for k in known:
        try:
            v = float(k)
            for nd in (0, 1, 2):
                expanded.add(f"{abs(v):.{nd}f}")
        except ValueError:
            pass
    nums = re.findall(r"\d[\d,]*(?:\.\d+)?", script)
    odd = []
    for n in nums:
        c = n.replace(",", "")
        if c in expanded or (c.isdigit() and int(c) <= 31) or re.fullmatch(r"20\d\d", c):
            continue
        odd.append(n)
    return sorted(set(odd))


def _shownotes(job: str, ep: dict, odd: list[str]) -> tuple[str, str]:
    """Returns (html, markdown) show notes."""
    data_sources = ["Yahoo Finance price data (via yfinance, delayed)",
                    "CNBC quote page (Swiss 10-year yield)",
                    "Forex Factory economic calendar"]
    news_data = json.loads((WORK_DIR / "news.json").read_text(encoding="utf-8"))
    feeds = sorted({i["source"] for i in news_data["general"]}
                   | ({"Yahoo Finance headlines"} if news_data["by_ticker"] else set()))
    tp = "".join(f"<li>{html.escape(t)}</li>" for t in ep["talking_points"])
    src = "".join(
        f'<li><a href="{html.escape(s.get("url", ""))}">{html.escape(s.get("name", s.get("url", "")))}</a></li>'
        if s.get("url") else f"<li>{html.escape(s.get('name', ''))}</li>" for s in ep["sources"])
    auto = "".join(f"<li>{html.escape(x)}</li>" for x in data_sources + [f"RSS: {f}" for f in feeds])
    h = (f"<p>{html.escape(ep['summary'])}</p>"
         f"<p><b>Talking points</b></p><ul>{tp}</ul>"
         f"<p><b>Sources</b></p><ul>{src}{auto}</ul>"
         f"<p><i>{DISCLAIMER}</i></p>")
    md = (f"{ep['summary']}\n\n**Talking points**\n" + "\n".join(f"- {t}" for t in ep["talking_points"])
          + "\n\n**Sources**\n" + "\n".join(f"- {s.get('name', '')} {s.get('url', '')}" for s in ep["sources"])
          + "\n" + "\n".join(f"- {x}" for x in data_sources + [f'RSS: {f}' for f in feeds])
          + f"\n\n_{DISCLAIMER}_\n")
    if odd:
        md += "\n<details><summary>Figures to double-check (not found in collected data)</summary>\n\n" \
              + ", ".join(odd) + "\n</details>\n"
    return h, md


def run_podcast(job: str, mode: str) -> None:
    s = settings()
    _podcast_context(job)
    label = "Morning Briefing" if job == "morning" else "Evening Briefing"
    prompt = claude_runner.build_prompt(f"{job}.md", _replacements(job))
    out = WORK_DIR / "episode.json"
    claude_runner.run(prompt, out)
    ep = _load_episode()

    words = len(ep["script"].split())
    lo, hi = s["podcast"]["words_min"], s["podcast"]["words_max"]
    log(f"script: {words} words (target {lo}-{hi})")
    if words < lo * 0.85 or words > hi * 1.15:
        fix = (prompt + f"\n\n# CORRECTION\nA first draft exists in work/episode.json but its script has "
               f"{words} words. Read it, then rewrite work/episode.json so the script has {lo}-{hi} words. "
               "Keep all facts; do not add numbers that are not in the data files or your sources.")
        claude_runner.run(fix, out)
        ep = _load_episode()
        words = len(ep["script"].split())
        log(f"script after correction: {words} words")

    odd = _audit_numbers(ep["script"])
    if odd:
        log(f"figures not found in collected data (check against sources): {', '.join(odd)}")
    now = now_local()
    stamp = now.strftime("%Y-%m-%d")
    tag = f"ep-{stamp}-{job}" if mode != "test" else f"test-ep-{stamp}-{job}-{now.strftime('%H%M')}"
    title = f"{label} | {now.strftime('%a %d %b %Y')} – {ep['headline']}"
    if mode == "test":
        title = "TEST – " + title
    mp3 = OUT_DIR / f"{tag}.mp3"
    duration = tts.synthesize(ep["script"], mp3)
    notes_html, notes_md = _shownotes(job, ep, odd)
    (OUT_DIR / f"{tag}-shownotes.html").write_text(notes_html, encoding="utf-8")
    (OUT_DIR / f"{tag}-script.txt").write_text(ep["script"], encoding="utf-8")
    step_summary(f"### {title}\n\n{words} words, {duration / 60:.1f} min\n\n{notes_md}")

    if not (is_ci() and github_api.available()):
        log(f"local run: not published. Files in {OUT_DIR}")
        return
    wait_until(job, mode, lead_seconds=90)  # Pages deployment takes about a minute
    meta = {"title": title, "summary": ep["summary"], "duration": round(duration),
            "published": datetime.now(timezone.utc).isoformat(), "job": job,
            "shownotes_html": notes_html}
    github_api.create_release(tag, title, notes_md + feed.meta_comment(meta), mp3)
    episodes = feed.prune_and_list(remove_tests=(mode != "test"))
    feed.build_site(episodes)
    set_output("deploy", "true")
    mark_done(job, mode)


# =====================================================================  telegram
def _fmt_event(e: dict) -> str:
    t = e.get("time_zurich") or ""
    extra = []
    if e.get("consensus"):
        extra.append(f"cons. {e['consensus']}")
    if e.get("previous"):
        extra.append(f"prev. {e['previous']}")
    tail = f" ({', '.join(extra)})" if extra else ""
    return f"- {t + ' ' if t else ''}{telegram.escape(e['country'])}: {telegram.escape(e['title'])}{tail}"


def fallback_agenda(cal: dict, header: str) -> str:
    """Plain formatting of the collected calendar (used on holidays and if Claude fails)."""
    lines = [f"<b>{telegram.escape(header)}</b>", ""]
    by_day: dict[str, list[str]] = {}
    for e in cal["economic_events"]:
        by_day.setdefault(e["date"], []).append(_fmt_event(e))
    for e in cal["earnings"] + cal["manual_events"]:
        name = e.get("company") or e.get("title")
        by_day.setdefault(e["date"], []).append(f"- {telegram.escape(name)}: {e.get('category', 'results')}")
    for e in cal["exchange_holidays"] + cal["expiries"]:
        by_day.setdefault(e["date"], []).append(f"- {telegram.escape(e['title'])}")
    multi = len(by_day) > 1
    for d in sorted(by_day):
        if multi:
            lines.append(f"<b>{date.fromisoformat(d).strftime('%a %d %b')}</b>")
        lines += by_day[d] + [""]
    if not by_day:
        lines.append("- No major scheduled events found.")
    lines.append("<i>All times Swiss time.</i>")
    return "\n".join(lines)


def _send(text: str, mode: str) -> None:
    if mode == "test":
        text = "[TEST] " + text
    if telegram.configured():
        telegram.send(text)
    else:
        log("Telegram not configured – message only saved to out/")
    (OUT_DIR).mkdir(exist_ok=True)
    (OUT_DIR / "last_telegram.txt").write_text(text, encoding="utf-8")


def run_agenda(mode: str) -> None:
    today = today_local()
    cal = econ_calendar.collect(today, today)
    write_json(WORK_DIR / "calendar.json", cal)
    holiday = calendar_six.six_holiday_name(today)
    if holiday:
        text = fallback_agenda(cal, f"{today.strftime('%a %d %b')}: SIX closed ({holiday}). No podcasts today.")
    else:
        try:
            out = WORK_DIR / "message.txt"
            claude_runner.run(claude_runner.build_prompt("daily_agenda.md", _replacements("agenda")), out)
            text = out.read_text(encoding="utf-8").strip()
        except Exception as exc:
            log(f"Claude failed for agenda: {exc}")
            telegram.alert(f"Daily agenda: Claude failed ({str(exc)[:150]}). Sending basic version.")
            text = fallback_agenda(cal, f"Agenda {today.strftime('%a %d %b %Y')}")
    wait_until("agenda", mode)
    _send(text, mode)
    mark_done("agenda", mode)


def run_weekly(mode: str) -> None:
    start, end = next_weekday_range(today_local())
    cal = econ_calendar.collect(start, end)
    write_json(WORK_DIR / "calendar.json", cal)
    rep = {"WEEK_FROM": start.strftime("%a %d %b"), "WEEK_TO": end.strftime("%a %d %b %Y")}
    try:
        out = WORK_DIR / "message.txt"
        claude_runner.run(claude_runner.build_prompt("weekly_preview.md", _replacements("weekly", rep)), out)
        text = out.read_text(encoding="utf-8").strip()
    except Exception as exc:
        log(f"Claude failed for weekly preview: {exc}")
        telegram.alert(f"Weekly preview: Claude failed ({str(exc)[:150]}). Sending basic version.")
        text = fallback_agenda(cal, f"Week ahead {rep['WEEK_FROM']} – {rep['WEEK_TO']}")
    wait_until("weekly", mode)
    _send(text, mode)
    mark_done("weekly", mode)
    if github_api.available():
        github_api.keepalive()


def flash_candidates(d: date) -> list[dict]:
    out = econ_calendar.earnings(d, d, groups=("smi", "smim"))
    for e in econ_calendar.manual_events(d, d):
        if e.get("flash") or e.get("category") == "earnings":
            out.append(e)
    return out


def run_flash(mode: str) -> None:
    today = today_local()
    cands = flash_candidates(today)
    write_json(WORK_DIR / "flash_candidates.json", cands)
    names = ", ".join(c.get("company") or c.get("title") for c in cands) or "none known"
    out = WORK_DIR / "message.txt"
    claude_runner.run(claude_runner.build_prompt("earnings_flash.md", _replacements("flash", {"COMPANIES": names})), out)
    text = out.read_text(encoding="utf-8").strip()
    if not text or text.upper().startswith("NONE"):
        log("flash: no fresh results found – nothing sent")
        return
    _send(text, mode)
    mark_done("flash", mode)


RUNNERS = {"morning": lambda m: run_podcast("morning", m), "evening": lambda m: run_podcast("evening", m),
           "agenda": run_agenda, "weekly": run_weekly, "flash": run_flash}

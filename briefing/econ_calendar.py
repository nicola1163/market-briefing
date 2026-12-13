"""Economic calendar, earnings dates, holidays and expiries for a date range (Zurich time)."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime

import requests
import yfinance as yf

from . import calendar_six
from .config import load_yaml, log, markets, tz

UA = {"User-Agent": "Mozilla/5.0 (market-briefing; personal use)"}
COUNTRY_NAMES = {"CHF": "Switzerland", "EUR": "Eurozone", "USD": "USA", "GBP": "UK",
                 "JPY": "Japan", "CNY": "China"}


def _forex_factory(start: date, end: date) -> tuple[list[dict], list[dict]]:
    cfg = load_yaml("feeds.yaml")
    countries = set(cfg.get("econ_countries") or [])
    high_only = set(cfg.get("econ_high_only") or [])
    try:
        resp = requests.get(cfg["econ_calendar_url"], headers=UA, timeout=30)
        resp.raise_for_status()
        raw = resp.json()
    except Exception as exc:
        log(f"economic calendar failed: {exc}")
        return [], []
    events, holidays = [], []
    for e in raw:
        if e.get("country") not in countries:
            continue
        dt = datetime.fromisoformat(e["date"])
        impact = e.get("impact", "")
        if impact == "Holiday":
            d = dt.date()
            if start <= d <= end:
                holidays.append({"date": d.isoformat(),
                                 "title": f"{COUNTRY_NAMES.get(e['country'], e['country'])}: {e['title']}",
                                 "source": "Forex Factory"})
            continue
        if e["country"] in high_only and impact != "High":
            continue
        if impact == "Low":
            continue
        no_time = dt.hour == 0 and dt.minute == 0
        local = dt.astimezone(tz())
        d = dt.date() if no_time else local.date()
        if not (start <= d <= end):
            continue
        events.append({
            "date": d.isoformat(),
            "time_zurich": None if no_time else local.strftime("%H:%M"),
            "country": COUNTRY_NAMES.get(e["country"], e["country"]),
            "title": e["title"],
            "impact": impact,
            "consensus": e.get("forecast") or None,
            "previous": e.get("previous") or None,
        })
    events.sort(key=lambda x: (x["date"], x["time_zurich"] or "99:99"))
    return events, holidays


def _earnings_one(ticker: str, name: str, group: str, start: date, end: date) -> dict | None:
    try:
        cal = yf.Ticker(ticker).calendar or {}
    except Exception:
        return None
    dates = cal.get("Earnings Date") or []
    if not dates:
        return None
    dates = [d if isinstance(d, date) else d.date() for d in dates]
    first = dates[0]
    if not (start <= first <= end):
        return None
    item = {"date": first.isoformat(), "company": name, "ticker": ticker, "group": group,
            "source": "Yahoo Finance (via yfinance)"}
    if len(dates) > 1 and dates[-1] != first:
        item["note"] = f"date not confirmed (window {first} to {dates[-1]})"
    if cal.get("Earnings Average") is not None:
        item["eps_consensus"] = cal.get("Earnings Average")
    return item


def earnings(start: date, end: date, groups=("smi", "smim", "earnings_watch_us", "earnings_watch_eu")) -> list[dict]:
    m = markets()
    labels = {"smi": "SMI", "smim": "SMIM", "earnings_watch_us": "US large cap",
              "earnings_watch_eu": "EU large cap"}
    jobs = [(t, n, labels[g]) for g in groups for t, n in (m.get(g) or {}).items()]
    with ThreadPoolExecutor(max_workers=8) as pool:
        res = list(pool.map(lambda j: _earnings_one(j[0], j[1], j[2], start, end), jobs))
    out = [r for r in res if r]
    out.sort(key=lambda x: (x["date"], x["group"], x["company"]))
    return out


def manual_events(start: date, end: date) -> list[dict]:
    out = []
    for e in load_yaml("events.yaml").get("events") or []:
        d = e.get("date")
        d = d if isinstance(d, date) else date.fromisoformat(str(d))
        if start <= d <= end:
            out.append({**e, "date": d.isoformat(), "source": "manual (config/events.yaml)"})
    return out


def collect(start: date, end: date) -> dict:
    econ, ff_holidays = _forex_factory(start, end)
    six = []
    d = start
    while d <= end:
        name = calendar_six.six_holiday_name(d)
        if name:
            six.append({"date": d.isoformat(), "title": f"SIX Swiss Exchange closed ({name})"})
        d = date.fromordinal(d.toordinal() + 1)
    nyse = [{"date": k.isoformat(), "title": f"NYSE/Nasdaq closed ({v})"}
            for k, v in sorted(calendar_six.nyse_holidays(start, end).items())]
    data = {
        "range": {"from": start.isoformat(), "to": end.isoformat()},
        "times": "All times are Swiss time (Europe/Zurich). time_zurich = null means no fixed time.",
        "economic_events": econ,
        "earnings": earnings(start, end),
        "manual_events": manual_events(start, end),
        "exchange_holidays": six + nyse + ff_holidays,
        "expiries": calendar_six.expiry_days(start, end),
        "sources": ["Forex Factory weekly calendar (nfs.faireconomy.media)",
                    "Yahoo Finance earnings calendar (via yfinance)",
                    "SIX holiday rules (config/holidays.yaml)", "NYSE holidays (python 'holidays')"],
    }
    log(f"calendar: {len(econ)} economic events, {len(data['earnings'])} earnings")
    return data

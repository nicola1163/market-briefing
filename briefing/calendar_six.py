"""SIX holidays, other exchange holidays and derivative expiry days."""
from __future__ import annotations

from datetime import date, timedelta

from dateutil.easter import easter

from .config import load_yaml


def six_holidays(year: int) -> dict[date, str]:
    cfg = load_yaml("holidays.yaml")
    out: dict[date, str] = {}
    for md, name in (cfg.get("fixed") or {}).items():
        m, d = (int(x) for x in str(md).split("-"))
        out[date(year, m, d)] = name
    e = easter(year)
    for off, name in (cfg.get("easter_offsets") or {}).items():
        out[e + timedelta(days=int(off))] = name
    for ds, name in (cfg.get("extra") or {}).items():
        d = date.fromisoformat(str(ds))
        if d.year == year:
            out[d] = name
    for ds in cfg.get("remove") or []:
        out.pop(date.fromisoformat(str(ds)), None)
    return out


def six_holiday_name(d: date) -> str | None:
    """Name of the SIX holiday on date d, or None if SIX trades (weekends return None)."""
    if d.weekday() >= 5:
        return None
    return six_holidays(d.year).get(d)


def is_six_trading_day(d: date) -> bool:
    return d.weekday() < 5 and six_holiday_name(d) is None


def prev_six_trading_day(d: date) -> date:
    d = d - timedelta(days=1)
    while not is_six_trading_day(d):
        d -= timedelta(days=1)
    return d


def next_six_trading_day(d: date) -> date:
    d = d + timedelta(days=1)
    while not is_six_trading_day(d):
        d += timedelta(days=1)
    return d


def nyse_holidays(start: date, end: date) -> dict[date, str]:
    try:
        import holidays as hol

        years = list(range(start.year, end.year + 1))
        cal = hol.financial_holidays("NYSE", years=years)
        return {d: n for d, n in cal.items() if start <= d <= end}
    except Exception:
        return {}


def third_friday(year: int, month: int) -> date:
    d = date(year, month, 15)
    while d.weekday() != 4:
        d += timedelta(days=1)
    return d


def expiry_days(start: date, end: date) -> list[dict]:
    """Monthly Eurex/SIX and US options expiry (third Friday). Quarterly = 'triple witching'."""
    out = []
    y, m = start.year, start.month
    while date(y, m, 1) <= end:
        tf = third_friday(y, m)
        quarterly = m in (3, 6, 9, 12)
        eurex = tf
        while not is_six_trading_day(eurex):  # Eurex moves expiry to the preceding trading day
            eurex -= timedelta(days=1)
        if start <= eurex <= end:
            out.append({
                "date": eurex.isoformat(),
                "title": ("Quarterly derivatives expiry (Eurex/SIX, 'triple witching')"
                          if quarterly else "Monthly options/futures expiry (Eurex/SIX)"),
                "category": "expiry",
            })
        if eurex != tf and start <= tf <= end:
            out.append({"date": tf.isoformat(), "title": "US monthly options expiry", "category": "expiry"})
        elif start <= tf <= end:
            out[-1]["title"] += " and US options expiry"
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out

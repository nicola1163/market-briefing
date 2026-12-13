"""Price data via yfinance (and CNBC for the Swiss 10Y yield).

Every number that ends up in a podcast must come from here or from a cited source.
Values that cannot be fetched are simply left out (never estimated).
"""
from __future__ import annotations

import math
import re
from datetime import datetime

import numpy as np
import pandas as pd
import requests
import yfinance as yf

from .config import log, markets, now_local, settings, tz

UA = {"User-Agent": "Mozilla/5.0 (market-briefing; personal use)"}


def _download(tickers: list[str], **kw) -> dict[str, pd.DataFrame]:
    if not tickers:
        return {}
    try:
        df = yf.download(tickers, group_by="ticker", progress=False, threads=True,
                         auto_adjust=False, **kw)
    except Exception as exc:  # network problems etc.
        log(f"yfinance download failed: {exc}")
        return {}
    out = {}
    for t in tickers:
        try:
            sub = df[t] if isinstance(df.columns, pd.MultiIndex) else df
            sub = sub.dropna(subset=["Close"])
            if len(sub):
                out[t] = sub
        except KeyError:
            pass
    missing = [t for t in tickers if t not in out]
    if missing:
        log(f"no data for: {', '.join(missing)}")
    return out


def _r(x, nd=2):
    if x is None:
        return None
    try:
        if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
            return None
        return round(float(x), nd)
    except (TypeError, ValueError):
        return None


def _row(ticker: str, name: str, daily: pd.DataFrame, intraday: pd.DataFrame | None,
         price_nd: int = 2) -> dict:
    s = daily["Close"].astype(float)
    last, last_date = float(s.iloc[-1]), s.index[-1]
    row = {"ticker": ticker, "name": name, "last": _r(last, price_nd),
           "bar_date": str(pd.Timestamp(last_date).date())}
    if len(s) >= 2:
        prev = float(s.iloc[-2])
        row["prev_close"] = _r(prev, price_nd)
        row["chg_abs"] = _r(last - prev, price_nd)
        row["chg_pct"] = _r((last / prev - 1) * 100, 2)
    # 20-day volatility of daily returns (excluding the latest move) and z-score
    win = int(settings().get("movers", {}).get("vol_window_days", 20))
    rets = np.log(s / s.shift(1)).dropna()
    if len(rets) >= win + 1:
        sigma = float(rets.iloc[-(win + 1):-1].std())
        if sigma > 0:
            row["vol20_daily_pct"] = _r(sigma * 100, 2)
            row["z"] = _r(float(rets.iloc[-1]) / sigma, 1)
    # year to date
    year = now_local().year
    prior = s[[pd.Timestamp(i).year < year for i in s.index]]
    if len(prior):
        row["ytd_pct"] = _r((last / float(prior.iloc[-1]) - 1) * 100, 1)
    # volume vs 20-day average (stocks only)
    if "Volume" in daily and daily["Volume"].fillna(0).sum() > 0 and len(daily) > win:
        v = daily["Volume"].astype(float)
        avg = float(v.iloc[-(win + 1):-1].mean())
        if avg > 0:
            row["volume_vs_20d_avg"] = _r(float(v.iloc[-1]) / avg, 1)
    if intraday is not None and len(intraday):
        ts = pd.Timestamp(intraday.index[-1])
        if ts.tzinfo is None:
            ts = ts.tz_localize("UTC")
        row["last_quote_time_zurich"] = ts.tz_convert(tz()).strftime("%Y-%m-%d %H:%M")
    return row


def _group(mapping: dict, daily: dict, intraday: dict | None = None, price_nd: int = 2) -> list[dict]:
    rows = []
    for t, name in (mapping or {}).items():
        if t in daily:
            try:
                rows.append(_row(t, name, daily[t], (intraday or {}).get(t), price_nd))
            except Exception as exc:
                log(f"could not compute {t}: {exc}")
    return rows


def _cnbc_yield(symbol: str, name: str) -> dict | None:
    url = ("https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol"
           f"?symbols={symbol}&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json")
    try:
        data = requests.get(url, headers=UA, timeout=20).json()
        q = data["FormattedQuoteResult"]["FormattedQuote"][0]
        last = float(q["last"].rstrip("%"))
        prev = float(q["previous_day_closing"].rstrip("%"))
        when = datetime.fromisoformat(re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", q["last_time"]))
        return {"ticker": symbol, "name": name, "last": _r(last, 3), "prev_close": _r(prev, 3),
                "chg_bp": _r((last - prev) * 100, 1),
                "last_quote_time_zurich": when.astimezone(tz()).strftime("%Y-%m-%d %H:%M"),
                "source": "CNBC"}
    except Exception as exc:
        log(f"CNBC yield {symbol} failed: {exc}")
        return None


def collect() -> dict:
    m = markets()
    cfg_movers = settings().get("movers", {})
    z_flag = float(cfg_movers.get("z_flag", 2.0))
    top_n = int(cfg_movers.get("top_n", 3))

    stock_tickers = list(m["smi"]) + list(m["smim"]) + list(m["swiss_indices"])
    glob = {**m["global_indices"], **m["futures"], **m["fx"], **m["commodities"],
            **m["crypto"], **m["rates"]["yfinance"]}
    daily = _download(stock_tickers + list(glob), period="1y", interval="1d")
    intraday = _download(list(m["swiss_indices"]) + list(glob), period="2d", interval="15m")

    smi = _group(m["smi"], daily)
    smim = _group(m["smim"], daily)
    smi.sort(key=lambda r: r.get("chg_pct") or 0, reverse=True)
    smim.sort(key=lambda r: r.get("chg_pct") or 0, reverse=True)

    def flagged(rows):
        return [r for r in rows if r.get("z") is not None and abs(r["z"]) >= z_flag]

    smim_notable = {r["ticker"]: r for r in flagged(smim) + smim[:top_n] + smim[-top_n:]}

    rates = _group(m["rates"]["yfinance"], daily, intraday, 3)
    for r in rates:  # yields: express change in basis points instead of percent
        if r.get("chg_abs") is not None:
            r["chg_bp"] = _r(r["chg_abs"] * 100, 1)
        for k in ("chg_pct", "chg_abs", "z", "vol20_daily_pct", "ytd_pct", "volume_vs_20d_avg"):
            r.pop(k, None)
    for sym, name in (m["rates"].get("cnbc") or {}).items():
        row = _cnbc_yield(sym, name)
        if row:
            rates.append(row)

    data = {
        "generated_at_zurich": now_local().strftime("%Y-%m-%d %H:%M"),
        "how_to_read": (
            f"chg_pct = change of 'last' vs previous daily close (in %). For markets that are "
            "still trading, 'last' is an intraday, delayed quote (see last_quote_time_zurich). "
            "bar_date = trading day of 'last'. z = latest daily log return divided by the "
            f"20-day volatility of daily returns (|z| >= {z_flag:.1f} is unusual). Yields: chg_bp = "
            "change in basis points. ytd_pct = change since last close of previous year. "
            "Missing fields mean the value was not available: do not estimate it."),
        "swiss_indices": _group(m["swiss_indices"], daily, intraday),
        "smi_breadth": {"up": sum(1 for r in smi if (r.get("chg_pct") or 0) > 0),
                        "down": sum(1 for r in smi if (r.get("chg_pct") or 0) < 0),
                        "total": len(smi)},
        "smi_constituents_sorted_by_change": smi,
        "smi_unusual_moves": flagged(smi),
        "smim_notable": sorted(smim_notable.values(), key=lambda r: r.get("chg_pct") or 0, reverse=True),
        "global_indices": _group(m["global_indices"], daily, intraday),
        "us_futures": _group(m["futures"], daily, intraday),
        "fx": _group(m["fx"], daily, intraday, 4),
        "rates_10y": rates,
        "commodities": _group(m["commodities"], daily, intraday),
        "crypto": _group(m["crypto"], daily, intraday, 0),
    }
    return data


def notable_tickers(market: dict) -> list[str]:
    """SMI tickers plus notable SMIM tickers (used for per-ticker news)."""
    t = [r["ticker"] for r in market.get("smi_constituents_sorted_by_change", [])]
    t += [r["ticker"] for r in market.get("smim_notable", [])]
    return list(dict.fromkeys(t))


def check_tickers() -> None:
    m = markets()
    all_t = []
    for k in ("smi", "smim", "swiss_indices", "global_indices", "futures", "fx", "commodities",
              "crypto", "earnings_watch_us", "earnings_watch_eu"):
        all_t += list(m.get(k) or {})
    all_t += list(m["rates"]["yfinance"])
    got = _download(all_t, period="5d", interval="1d")
    for t in all_t:
        print(("OK      " if t in got else "MISSING ") + t)
    for sym, name in (m["rates"].get("cnbc") or {}).items():
        print(("OK      " if _cnbc_yield(sym, name) else "MISSING ") + sym)

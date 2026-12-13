"""Headlines from free RSS feeds (no paywall circumvention: only what the feeds publish)."""
from __future__ import annotations

import html
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import feedparser
import requests

from .config import load_yaml, log, markets, now_local, settings, tz

UA = {"User-Agent": "Mozilla/5.0 (market-briefing; personal use)"}


def _clean(text: str, limit: int = 350) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit] + ("…" if len(text) > limit else "")


def _fetch(source: str, url: str, since: datetime, max_items: int, ticker: str | None = None) -> list[dict]:
    try:
        resp = requests.get(url, headers=UA, timeout=20)
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)
    except Exception as exc:
        log(f"RSS {source} failed: {exc}")
        return []
    items = []
    for e in feed.entries[: max_items * 2]:
        st = e.get("published_parsed") or e.get("updated_parsed")
        if not st:
            continue
        pub = datetime(*st[:6], tzinfo=timezone.utc).astimezone(tz())
        if pub < since:
            continue
        item = {"source": source, "published_zurich": pub.strftime("%Y-%m-%d %H:%M"),
                "title": _clean(e.get("title", ""), 250), "link": e.get("link", ""),
                "summary": _clean(e.get("summary", ""))}
        if ticker:
            item["ticker"] = ticker
        items.append(item)
        if len(items) >= max_items:
            break
    return items


def collect(job: str, tickers: list[str]) -> dict:
    cfg = load_yaml("feeds.yaml")
    ncfg = settings().get("news", {})
    hours = ncfg.get("evening_hours_back" if job == "evening" else "morning_hours_back", 15)
    max_items = int(ncfg.get("max_items_per_feed", 40))
    since = now_local() - timedelta(hours=hours)

    names = {**markets()["smi"], **markets()["smim"]}
    jobs = [(src, url, None) for src, url in (cfg.get("rss") or {}).items()]
    tmpl = cfg.get("yahoo_ticker_rss")
    if tmpl:
        jobs += [(f"Yahoo Finance ({names.get(t, t)})", tmpl.format(ticker=t), t) for t in tickers]

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda j: _fetch(j[0], j[1], since, max_items, j[2]), jobs))

    seen, general, per_ticker = set(), [], {}
    for items in results:
        for it in items:
            key = it["link"] or it["title"]
            if key in seen:
                continue
            seen.add(key)
            if it.get("ticker"):
                per_ticker.setdefault(it["ticker"], []).append(it)
            else:
                general.append(it)
    general.sort(key=lambda i: i["published_zurich"], reverse=True)
    log(f"news: {len(general)} general items, {sum(len(v) for v in per_ticker.values())} ticker items")
    return {
        "window": f"items published since {since.strftime('%Y-%m-%d %H:%M')} Zurich time",
        "note": "Headlines and teasers only. Open a link with WebFetch if you need details; "
                "if a page is paywalled, do not try to bypass it, use another free source.",
        "general": general,
        "by_ticker": per_ticker,
    }

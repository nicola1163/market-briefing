"""Telegram Bot API: send messages (HTML formatting with a plain-text fallback)."""
from __future__ import annotations

import re

import requests

from .config import env, log

LIMIT = 3900  # Telegram allows 4096 characters per message


def configured() -> bool:
    return bool(env("TELEGRAM_BOT_TOKEN") and env("TELEGRAM_CHAT_ID"))


def _chunks(text: str) -> list[str]:
    parts, cur = [], ""
    for line in text.splitlines(keepends=True):
        if len(cur) + len(line) > LIMIT and cur:
            parts.append(cur)
            cur = ""
        cur += line
    if cur.strip():
        parts.append(cur)
    return parts


def _post(text: str, html: bool) -> requests.Response:
    url = f"https://api.telegram.org/bot{env('TELEGRAM_BOT_TOKEN')}/sendMessage"
    data = {"chat_id": env("TELEGRAM_CHAT_ID"), "text": text, "disable_web_page_preview": "true"}
    if html:
        data["parse_mode"] = "HTML"
    return requests.post(url, data=data, timeout=30)


def send(text: str, html: bool = True) -> None:
    if not configured():
        raise RuntimeError("TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID are not set")
    for part in _chunks(text.strip()):
        r = _post(part, html)
        if r.status_code == 400 and html:
            # formatting problem: send without HTML instead of failing
            log(f"Telegram rejected HTML ({r.text[:120]}), sending as plain text")
            plain = re.sub(r"<[^>]+>", "", part).replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
            r = _post(plain, False)
        if r.status_code != 200:
            raise RuntimeError(f"Telegram error {r.status_code}: {r.text[:200]}")
    log("Telegram message sent")


def alert(text: str) -> None:
    """Best effort warning; never raises."""
    try:
        if configured():
            _post("⚠️ " + text, False)
    except Exception as exc:
        log(f"could not send alert: {exc}")


def escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

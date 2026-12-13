"""Configuration loading, paths and time helpers."""
from __future__ import annotations

import json
import os
from datetime import datetime, date, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
PROMPT_DIR = ROOT / "prompts"
WORK_DIR = ROOT / "work"
OUT_DIR = ROOT / "out"
SITE_DIR = ROOT / "_site"
ASSETS_DIR = ROOT / "assets"

JOBS = ("morning", "evening", "agenda", "weekly", "flash")
PODCAST_JOBS = ("morning", "evening")


def load_yaml(name: str) -> dict:
    with open(CONFIG_DIR / name, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


_settings: dict | None = None
_markets: dict | None = None


def settings() -> dict:
    global _settings
    if _settings is None:
        _settings = load_yaml("settings.yaml")
    return _settings


def markets() -> dict:
    global _markets
    if _markets is None:
        _markets = load_yaml("markets.yaml")
    return _markets


def tz() -> ZoneInfo:
    return ZoneInfo(settings().get("timezone", "Europe/Zurich"))


def now_local() -> datetime:
    override = os.environ.get("BRIEFING_NOW")  # for testing, e.g. 2026-12-14T06:20
    if override:
        dt = datetime.fromisoformat(override)
        return dt if dt.tzinfo else dt.replace(tzinfo=tz())
    return datetime.now(tz())


def today_local() -> date:
    return now_local().date()


def parse_hhmm(s: str) -> time:
    h, m = s.split(":")
    return time(int(h), int(m))


def local_dt(d: date, hhmm: str) -> datetime:
    return datetime.combine(d, parse_hhmm(hhmm), tzinfo=tz())


def env(name: str, default: str | None = None) -> str | None:
    v = os.environ.get(name)
    return v if v not in (None, "") else default


def is_ci() -> bool:
    return env("GITHUB_ACTIONS") == "true"


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2, default=str)


def read_json(path: Path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def log(msg: str) -> None:
    print(f"[{datetime.now(tz()).strftime('%H:%M:%S')}] {msg}", flush=True)


def set_output(name: str, value: str) -> None:
    """Write a GitHub Actions step output (no-op locally)."""
    path = env("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"{name}={value}\n")


def step_summary(text: str) -> None:
    path = env("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(text + "\n")


WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def day_matches(spec: str, d: date) -> bool:
    spec = spec.strip().lower()
    wd = WEEKDAYS[d.weekday()]
    if "-" in spec:
        a, b = spec.split("-")
        return WEEKDAYS.index(a) <= d.weekday() <= WEEKDAYS.index(b)
    return wd in [s.strip() for s in spec.split(",")]


def next_weekday_range(d: date) -> tuple[date, date]:
    """Monday..Friday of the week following date d (used on Sundays)."""
    monday = d + timedelta(days=(7 - d.weekday()) % 7 or 7)
    return monday, monday + timedelta(days=4)

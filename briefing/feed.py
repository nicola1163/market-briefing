"""Podcast RSS feed (Apple Podcasts compatible) built from the GitHub releases."""
from __future__ import annotations

import html
import json
import re
import shutil
from datetime import datetime
from email.utils import format_datetime
from xml.sax.saxutils import escape

from . import github_api
from .config import ASSETS_DIR, SITE_DIR, log, settings

META_RE = re.compile(r"<!--\s*episode-meta\s*(\{.*?\})\s*-->", re.S)
EPISODE_PREFIXES = ("ep-", "test-ep-")


def meta_comment(meta: dict) -> str:
    return "\n\n<!-- episode-meta " + json.dumps(meta, ensure_ascii=False).replace("--", "- -") + " -->\n"


def _episodes(releases: list[dict]) -> list[dict]:
    eps = []
    for rel in releases:
        if not rel["tag_name"].startswith(EPISODE_PREFIXES) or rel.get("draft"):
            continue
        m = META_RE.search(rel.get("body") or "")
        mp3 = next((a for a in rel.get("assets", []) if a["name"].endswith(".mp3")), None)
        if not m or not mp3:
            continue
        meta = json.loads(m.group(1))
        meta.update({"tag": rel["tag_name"], "url": mp3["browser_download_url"], "size": mp3["size"],
                     "release": rel})
        eps.append(meta)
    eps.sort(key=lambda e: e["published"], reverse=True)
    return eps


def prune_and_list(remove_tests: bool) -> list[dict]:
    keep = int(settings()["podcast"].get("keep_episodes", 20))
    eps = _episodes(github_api.list_releases())
    if remove_tests:
        for e in [e for e in eps if e["tag"].startswith("test-")]:
            github_api.delete_release(e["release"])
        eps = [e for e in eps if not e["tag"].startswith("test-")]
    for e in eps[keep:]:
        github_api.delete_release(e["release"])
    return eps[:keep]


def build_site(episodes: list[dict]) -> None:
    p = settings()["podcast"]
    base = github_api.pages_url()
    SITE_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy(ASSETS_DIR / "cover.png", SITE_DIR / "cover.png")
    cover = base + "cover.png"
    now = format_datetime(datetime.now().astimezone())

    items = []
    for e in episodes:
        notes = e.get("shownotes_html", "").replace("]]>", "]]&gt;")
        items.append(f"""    <item>
      <title>{escape(e['title'])}</title>
      <description><![CDATA[{notes}]]></description>
      <content:encoded><![CDATA[{notes}]]></content:encoded>
      <itunes:summary>{escape(e.get('summary', ''))}</itunes:summary>
      <enclosure url="{escape(e['url'])}" length="{e['size']}" type="audio/mpeg"/>
      <guid isPermaLink="false">{escape(e['tag'])}</guid>
      <pubDate>{format_datetime(datetime.fromisoformat(e['published']))}</pubDate>
      <itunes:duration>{int(e.get('duration', 0))}</itunes:duration>
      <itunes:episodeType>full</itunes:episodeType>
      <itunes:explicit>false</itunes:explicit>
      <itunes:image href="{cover}"/>
    </item>""")

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"
     xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{escape(p['title'])}</title>
    <link>{base}</link>
    <atom:link href="{base}feed.xml" rel="self" type="application/rss+xml"/>
    <language>{p.get('language', 'en')}</language>
    <description>{escape(p['description'])}</description>
    <itunes:subtitle>{escape(p.get('subtitle', ''))}</itunes:subtitle>
    <itunes:summary>{escape(p['description'])}</itunes:summary>
    <itunes:author>{escape(p['author'])}</itunes:author>
    <itunes:image href="{cover}"/>
    <image><url>{cover}</url><title>{escape(p['title'])}</title><link>{base}</link></image>
    <itunes:category text="{escape(p.get('category', 'Business'))}">
      <itunes:category text="{escape(p.get('subcategory', 'Investing'))}"/>
    </itunes:category>
    <itunes:explicit>false</itunes:explicit>
    <itunes:type>episodic</itunes:type>
    <itunes:block>Yes</itunes:block>
    <lastBuildDate>{now}</lastBuildDate>
{chr(10).join(items)}
  </channel>
</rss>
"""
    (SITE_DIR / "feed.xml").write_text(xml, encoding="utf-8")
    rows = "\n".join(f"<li>{html.escape(e['title'])} – <a href=\"{html.escape(e['url'])}\">MP3</a></li>"
                     for e in episodes)
    (SITE_DIR / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(p['title'])}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem;line-height:1.5}}
img{{width:160px;border-radius:12px}} code{{background:#eee;padding:2px 6px;border-radius:4px;word-break:break-all}}</style>
</head><body><img src="cover.png" alt="">
<h1>{html.escape(p['title'])}</h1>
<p>Podcast feed: <code>{base}feed.xml</code></p>
<p>Apple Podcasts: Library → ⋯ → <em>Follow a Show by URL</em>, then paste the feed address.</p>
<h2>Episodes</h2><ul>{rows}</ul>
<p><small>Automatically generated. For information only, not investment advice.</small></p>
</body></html>
""", encoding="utf-8")
    log(f"feed built with {len(episodes)} episodes -> {base}feed.xml")

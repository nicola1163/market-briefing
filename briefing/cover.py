"""Generates the podcast cover (3000x3000 PNG, as required by Apple Podcasts)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import ASSETS_DIR, settings

FONTS = ["/System/Library/Fonts/Helvetica.ttc", "/Library/Fonts/Arial Bold.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def _font(size: int, index: int = 1):
    for f in FONTS:
        if Path(f).exists():
            try:
                return ImageFont.truetype(f, size, index=index if f.endswith(".ttc") else 0)
            except Exception:
                continue
    return ImageFont.load_default(size=size)


def make(path: Path | None = None) -> Path:
    path = path or ASSETS_DIR / "cover.png"
    W = 3000
    img = Image.new("RGB", (W, W), (12, 27, 51))
    d = ImageDraw.Draw(img)
    for y in range(W):  # subtle vertical gradient
        c = int(12 + 18 * y / W), int(27 + 25 * y / W), int(51 + 40 * y / W)
        d.line([(0, y), (W, y)], fill=c)
    # stylised price line
    pts = [(300, 2470), (700, 2350), (1000, 2420), (1400, 2200), (1750, 2280), (2150, 2010), (2700, 1880)]
    d.line(pts, fill=(196, 160, 82), width=36, joint="curve")
    # red square with white cross (accent)
    d.rounded_rectangle([300, 300, 700, 700], radius=40, fill=(213, 43, 30))
    d.rectangle([460, 380, 540, 620], fill="white")
    d.rectangle([380, 460, 620, 540], fill="white")
    title = settings()["podcast"]["title"].upper().split()
    big = _font(330)
    y = 950
    for word in title:
        d.text((300, y), word, font=big, fill="white")
        y += 380
    d.text((300, 2600), "MORNING  ·  EVENING  ·  SMI FOCUS", font=_font(120, 0), fill=(190, 200, 215))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG", optimize=True)
    return path

"""Text-to-speech with edge-tts (free Microsoft neural voices), output MP3."""
from __future__ import annotations

import asyncio
import re
import time
from pathlib import Path

import edge_tts
from mutagen.mp3 import MP3

from .config import log, settings


def clean_for_speech(text: str) -> str:
    text = re.sub(r"[*_#`>]+", "", text)            # markdown leftovers
    text = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", text)  # links
    text = text.replace("&", " and ").replace("%", " percent")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


async def _synth(text: str, out: Path) -> None:
    v = settings().get("voice", {})
    com = edge_tts.Communicate(text, v.get("name", "en-GB-RyanNeural"),
                               rate=v.get("rate", "+0%"), pitch=v.get("pitch", "+0Hz"))
    await com.save(str(out))


def synthesize(text: str, out: Path) -> float:
    """Create the MP3 and return its duration in seconds."""
    out.parent.mkdir(parents=True, exist_ok=True)
    text = clean_for_speech(text)
    for attempt in range(1, 4):
        try:
            asyncio.run(_synth(text, out))
            dur = MP3(str(out)).info.length
            if dur > 10:
                log(f"audio: {out.name}, {dur / 60:.1f} min")
                return dur
            raise RuntimeError("audio unexpectedly short")
        except Exception as exc:
            log(f"TTS attempt {attempt} failed: {exc}")
            time.sleep(10 * attempt)
    raise RuntimeError("edge-tts failed three times")

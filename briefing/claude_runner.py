"""Runs Claude Code headless (claude -p) with the user's subscription (CLAUDE_CODE_OAUTH_TOKEN)."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .config import PROMPT_DIR, ROOT, log, settings

TOOLS = "Read,Write,WebSearch,WebFetch"


def build_prompt(job_prompt: str, replacements: dict[str, str], include_style: bool = True) -> str:
    parts = []
    if include_style:
        parts.append((PROMPT_DIR / "style.md").read_text(encoding="utf-8"))
    parts.append((PROMPT_DIR / job_prompt).read_text(encoding="utf-8"))
    parts.append((PROMPT_DIR / "_rules.md").read_text(encoding="utf-8"))
    text = "\n\n---\n\n".join(parts)
    for k, v in replacements.items():
        text = text.replace("{{" + k + "}}", str(v))
    return text


def run(prompt: str, expected: Path, attempts: int = 2) -> None:
    """Run Claude until `expected` exists. Raises RuntimeError on failure."""
    exe = shutil.which("claude")
    if not exe:
        raise RuntimeError("Claude Code CLI not found. Install: npm install -g @anthropic-ai/claude-code")
    cfg = settings().get("claude", {})
    timeout = int(cfg.get("timeout_minutes", 25)) * 60
    cmd = [exe, "-p", "--model", str(cfg.get("model", "sonnet")),
           "--allowedTools", TOOLS, "--disallowedTools", "Bash,Edit",
           "--output-format", "json"]
    last_err = ""
    for i in range(1, attempts + 1):
        if expected.exists():
            expected.unlink()
        log(f"Claude run {i}/{attempts} -> {expected.name}")
        try:
            proc = subprocess.run(cmd, input=prompt, text=True, capture_output=True,
                                  cwd=ROOT, timeout=timeout)
        except subprocess.TimeoutExpired:
            last_err = f"timeout after {timeout // 60} min"
            log(last_err)
            continue
        info = {}
        try:
            info = json.loads(proc.stdout or "{}")
        except json.JSONDecodeError:
            pass
        log(f"Claude finished: exit={proc.returncode} turns={info.get('num_turns')} "
            f"duration={round((info.get('duration_ms') or 0) / 1000)}s error={info.get('is_error')}")
        if expected.exists() and expected.stat().st_size > 0:
            return
        last_err = (info.get("result") or proc.stderr or proc.stdout or "")[-800:]
        log(f"expected output missing. Claude said: {last_err}")
    raise RuntimeError(f"Claude did not produce {expected.name}: {last_err}")

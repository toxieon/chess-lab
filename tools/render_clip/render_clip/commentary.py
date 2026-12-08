"""Load and validate commentary.json."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


ALLOWED_TONES = frozenset({"hype", "neutral", "oops"})


@dataclass(frozen=True)
class CommentaryEntry:
    ply: int
    text: str
    tone: str


def _validate_entry(raw: Any, index: int) -> CommentaryEntry:
    if not isinstance(raw, dict):
        raise ValueError(f"commentary[{index}] must be an object")
    if "ply" not in raw:
        raise ValueError(f"commentary[{index}] missing required field 'ply'")
    if "text" not in raw:
        raise ValueError(f"commentary[{index}] missing required field 'text'")
    ply = raw["ply"]
    if not isinstance(ply, int) or isinstance(ply, bool):
        raise ValueError(f"commentary[{index}].ply must be an integer")
    if ply < 1:
        raise ValueError(f"commentary[{index}].ply must be >= 1 (got {ply})")
    text = raw["text"]
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"commentary[{index}].text must be a non-empty string")
    tone = raw.get("tone", "neutral")
    if not isinstance(tone, str):
        raise ValueError(f"commentary[{index}].tone must be a string")
    tone_key = tone.strip().lower()
    if tone_key not in ALLOWED_TONES:
        tone_key = "neutral"
    return CommentaryEntry(ply=ply, text=text.strip(), tone=tone_key)


def load_commentary(path: Path) -> list[CommentaryEntry]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, list):
        raise ValueError("commentary.json must be a JSON array")
    entries = [_validate_entry(item, i) for i, item in enumerate(data)]

    seen: set[int] = set()
    for entry in entries:
        if entry.ply in seen:
            raise ValueError(f"duplicate commentary for ply {entry.ply}")
        seen.add(entry.ply)
    return entries


def commentary_by_ply(entries: list[CommentaryEntry]) -> dict[int, CommentaryEntry]:
    return {e.ply: e for e in entries}


def commentary_ply_set(entries: list[CommentaryEntry]) -> set[int]:
    return {e.ply for e in entries}
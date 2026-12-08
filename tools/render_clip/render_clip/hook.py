"""Parse hook text from post.md."""

from __future__ import annotations

import re
from pathlib import Path


_HOOK_LINE = re.compile(r"^\s*[Hh]ook:\s*(.+?)\s*$")
_SECTION_HEADER = re.compile(r"^##\s+Hook\s*$", re.IGNORECASE)


def parse_hook_from_text(text: str) -> str | None:
    lines = text.splitlines()
    for line in lines:
        match = _HOOK_LINE.match(line)
        if match:
            hook = match.group(1).strip()
            return hook or None

    for i, line in enumerate(lines):
        if _SECTION_HEADER.match(line):
            for j in range(i + 1, len(lines)):
                candidate = lines[j].strip()
                if not candidate:
                    continue
                if candidate.startswith("#"):
                    break
                return candidate
            break
    return None


def load_hook(post_path: Path | None, pgn_path: Path) -> str | None:
    candidates: list[Path] = []
    if post_path is not None:
        candidates.append(post_path)
    sibling = pgn_path.with_name("post.md")
    if sibling not in candidates:
        candidates.append(sibling)

    for path in candidates:
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            hook = parse_hook_from_text(text)
            if hook:
                return hook
    return None
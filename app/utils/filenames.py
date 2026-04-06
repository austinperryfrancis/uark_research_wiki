from __future__ import annotations

import re


_SAFE = re.compile(r"[^A-Za-z0-9 _.-]+")


def sanitize_filename(text: str, max_length: int = 90) -> str:
    cleaned = _SAFE.sub("", text).strip().replace("  ", " ")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned[:max_length].rstrip(" ._") or "Untitled"


def paper_note_filename(year: int | None, title: str) -> str:
    year_part = str(year) if year else "UnknownYear"
    return f"{year_part} - {sanitize_filename(title)}.md"


def entity_note_filename(name: str) -> str:
    return f"{sanitize_filename(name)}.md"

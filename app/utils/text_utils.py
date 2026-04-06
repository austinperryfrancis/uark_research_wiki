from __future__ import annotations

import json
import re
from typing import Any

import yaml


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def first_nonempty(lines: list[str]) -> str:
    for line in lines:
        cleaned = normalize_whitespace(line)
        if cleaned:
            return cleaned
    return ""


def extract_title_from_text(text: str) -> str:
    for line in text.splitlines()[:30]:
        stripped = normalize_whitespace(line)
        stripped = re.sub(r"^#{1,6}\s*", "", stripped).strip()
        if 5 < len(stripped) < 180 and not stripped.lower().startswith(("abstract", "introduction")):
            return stripped
    return "Unknown Title"


def extract_json_object(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    repaired = re.sub(r",\s*([}\]])", r"\1", text)
    try:
        return json.loads(repaired)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", repaired, re.DOTALL)
        if match:
            candidate = re.sub(r",\s*([}\]])", r"\1", match.group(0))
            return json.loads(candidate)
        raise


def split_related_notes(raw: Any) -> list[str]:
    if isinstance(raw, list):
        return [str(item).strip() for item in raw if str(item).strip()]
    if isinstance(raw, str) and raw.strip():
        return [part.strip() for part in raw.split(",") if part.strip()]
    return []


def split_into_chunks(text: str, chunk_size: int = 18000, overlap_chars: int = 1500) -> list[str]:
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    if not paragraphs:
        return [text.strip()] if text.strip() else []

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for paragraph in paragraphs:
        paragraph_len = len(paragraph)
        if current and current_len + paragraph_len + 2 > chunk_size:
            chunk = "\n\n".join(current).strip()
            if chunk:
                chunks.append(chunk)
            if overlap_chars > 0 and chunk:
                overlap_text = chunk[-overlap_chars:]
                current = [overlap_text, paragraph]
                current_len = len(overlap_text) + paragraph_len
            else:
                current = [paragraph]
                current_len = paragraph_len
            continue
        current.append(paragraph)
        current_len += paragraph_len + 2

    final_chunk = "\n\n".join(current).strip()
    if final_chunk:
        chunks.append(final_chunk)
    return chunks


def extract_front_matter_excerpt(text: str, max_chars: int = 12000) -> str:
    cleaned = text.strip()
    if len(cleaned) <= max_chars:
        return cleaned

    lower = cleaned.lower()
    markers = [
        "abstract",
        "\nabstract",
        "1 introduction",
        "\nintroduction",
        "introduction",
    ]
    start = 0
    for marker in markers:
        pos = lower.find(marker)
        if pos != -1:
            start = max(0, pos - 1000)
            break

    excerpt = cleaned[start : start + max_chars]
    return excerpt.strip()


def strip_frontmatter(text: str) -> str:
    cleaned = text.strip()
    if not cleaned.startswith("---"):
        return cleaned
    parts = cleaned.split("---", 2)
    if len(parts) < 3:
        return cleaned
    return parts[2].strip()


def parse_frontmatter(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if not cleaned.startswith("---"):
        return {}
    try:
        _, fm_text, _ = cleaned.split("---", 2)
    except ValueError:
        return {}
    return yaml.safe_load(fm_text) or {}

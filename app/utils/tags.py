from __future__ import annotations

import re


_TAG_SAFE = re.compile(r"[^a-z0-9/_-]+")


def normalize_tag(tag: str) -> str:
    cleaned = tag.strip().lower().replace(" ", "-")
    cleaned = _TAG_SAFE.sub("", cleaned)
    cleaned = re.sub(r"-{2,}", "-", cleaned)
    cleaned = re.sub(r"/{2,}", "/", cleaned)
    return cleaned.strip("-/_")


def merge_tags(*groups: list[str]) -> list[str]:
    seen: set[str] = set()
    merged: list[str] = []
    for group in groups:
        for tag in group:
            normalized = normalize_tag(tag)
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            merged.append(normalized)
    return merged


def structural_tags(topic: str, subtopic: str, identification: str, data: str) -> list[str]:
    tags: list[str] = []
    for prefix, value in [
        ("topic", topic),
        ("subtopic", subtopic),
        ("method", identification),
        ("dataset", data),
    ]:
        if value and value.lower() != "unknown":
            tags.append(f"{prefix}/{normalize_tag(value)}")
    return tags

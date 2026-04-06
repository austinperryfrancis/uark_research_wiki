from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any
import json
import logging

from app.indexing.index_store import IndexStore
from app.notes.renderer import render_entity_note
from app.notes.writer import write_text_atomic
from app.providers.base import ChatMessage, LLMProvider
from app.utils.text_utils import extract_front_matter_excerpt, normalize_whitespace
from app.utils.time_utils import iso_now


logger = logging.getLogger(__name__)


def _note_link(row: Any) -> str:
    note_path = row["note_path"]
    if note_path:
        return f"[[{Path(note_path).stem}]]"
    return str(row["title"] or "unknown")


def _parse_authors(raw: str | None) -> list[str]:
    try:
        return [str(item).strip() for item in json.loads(raw or "[]") if str(item).strip()]
    except json.JSONDecodeError:
        return []


def collect_entity_rows(index: IndexStore, field: str, value: str) -> list[Any]:
    target = value.strip().lower()
    rows: list[Any] = []
    for row in index.all_papers():
        candidate = str(row[field] or "").strip().lower()
        if candidate == target:
            rows.append(row)
    return rows


def collect_author_rows(index: IndexStore, author: str) -> list[Any]:
    target = author.strip().lower()
    rows: list[Any] = []
    for row in index.all_papers():
        authors = [item.lower() for item in _parse_authors(row["authors"])]
        if target in authors:
            rows.append(row)
    return rows


def build_source_bundle(vault_path: Path, rows: list[Any], max_chars: int = 2400) -> tuple[str, list[str]]:
    bundles: list[str] = []
    links: list[str] = []
    for row in rows:
        note_path = row["note_path"]
        if not note_path:
            continue
        full_path = vault_path / note_path
        if not full_path.exists():
            continue
        raw_text = full_path.read_text(encoding="utf-8")
        excerpt = extract_front_matter_excerpt(raw_text, max_chars=max_chars)
        bundle = [
            f"### {_note_link(row)}",
            f"- Title: {row['title'] or 'unknown'}",
            f"- Year: {row['year'] or 'unknown'}",
            f"- Topic: {row['topic'] or 'unknown'}",
            f"- Identification: {row['identification'] or 'unknown'}",
            f"- Dataset: {row['data'] or 'unknown'}",
            "",
            excerpt,
        ]
        bundles.append("\n".join(bundle).strip())
        links.append(Path(note_path).stem)
    return "\n\n".join(bundles), links


def build_fallback_synthesis(
    title: str,
    entity_label: str,
    rows: list[Any],
    related_links: list[str],
) -> str:
    paper_lines = [f"- {_note_link(row)}" for row in rows]
    related_lines = [f"- [[{link}]]" for link in related_links]
    return "\n".join(
        [
            f"## Overview",
            "",
            f"This {entity_label.lower()} note currently contains the papers associated with **{title}**.",
            "",
            "## Papers",
            *paper_lines,
            "",
            "## Related Notes",
            *(related_lines or ["- unknown"]),
        ]
    )


def synthesize_entity_note(
    *,
    vault_path: Path,
    index: IndexStore,
    provider: LLMProvider | None,
    prompt_text: str,
    title: str,
    entity_label: str,
    rows: list[Any],
    output_path: Path,
    extra_context: dict[str, Any] | None = None,
) -> Path:
    source_bundle, related_links = build_source_bundle(vault_path, rows)
    if provider is None or not source_bundle.strip():
        body = build_fallback_synthesis(title, entity_label, rows, related_links)
    else:
        context = {
            "title": title,
            "entity_label": entity_label,
            "source_count": len(rows),
            "sources": source_bundle,
        }
        if extra_context:
            context.update(extra_context)
        prompt = prompt_text.format(**context)
        logger.info("running %s synthesis against %s source notes", entity_label.lower(), len(rows))
        raw = provider.chat(
            [
                ChatMessage(role="system", content=f"You write concise, high-signal {entity_label.lower()} synthesis notes for an academic finance wiki."),
                ChatMessage(role="user", content=prompt),
            ]
        )
        body = raw.strip() or build_fallback_synthesis(title, entity_label, rows, related_links)

    frontmatter: dict[str, Any] = {
        "title": title,
        "entity_type": entity_label.lower(),
        "source_count": len(rows),
        "date_updated": iso_now(),
    }
    if related_links:
        frontmatter["related_papers"] = related_links
    write_text_atomic(output_path, render_entity_note(title, [body], frontmatter))
    return output_path


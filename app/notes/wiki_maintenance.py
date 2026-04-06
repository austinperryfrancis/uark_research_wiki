from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Iterable

import json

from app.indexing.index_store import IndexStore
from app.notes.linker import entity_note_path
from app.notes.renderer import render_entity_note
from app.notes.writer import write_text_atomic
from app.utils.time_utils import iso_now


@dataclass(slots=True)
class WikiHealthReport:
    missing_entity_notes: list[str]
    orphan_candidate_notes: list[str]
    stale_candidate_notes: list[str]


def _paper_link(row) -> str:
    note_path = row["note_path"]
    return f"[[{Path(note_path).stem}]]" if note_path else row["title"]


def _authors_from_row(row) -> list[str]:
    try:
        return [str(item) for item in json.loads(row["authors"] or "[]") if str(item).strip()]
    except json.JSONDecodeError:
        return []


def _collect_entities(index: IndexStore) -> dict[str, set[str]]:
    topics: dict[str, set[str]] = {}
    methods: dict[str, set[str]] = {}
    datasets: dict[str, set[str]] = {}
    authors: dict[str, set[str]] = {}

    for row in index.all_papers():
        note_link = _paper_link(row)
        topic = (row["topic"] or "").strip()
        if topic and topic != "unknown":
            topics.setdefault(topic, set()).add(note_link)
        method = (row["identification"] or "").strip()
        if method and method != "unknown":
            methods.setdefault(method, set()).add(note_link)
        dataset = (row["data"] or "").strip()
        if dataset and dataset != "unknown":
            datasets.setdefault(dataset, set()).add(note_link)
        for author in _authors_from_row(row):
            if author and author != "unknown":
                authors.setdefault(author, set()).add(note_link)

    return {"topics": topics, "methods": methods, "datasets": datasets, "authors": authors}


def refresh_index_page(vault_path: Path, index: IndexStore) -> Path:
    rows = index.all_papers()
    entities = _collect_entities(index)
    lines: list[str] = [
        "# Index",
        "",
        f"- Updated: {iso_now()}",
        f"- Papers: {len(rows)}",
        f"- Topics: {len(entities['topics'])}",
        f"- Methods: {len(entities['methods'])}",
        f"- Datasets: {len(entities['datasets'])}",
        f"- Authors: {len(entities['authors'])}",
        "",
        "## Papers",
    ]
    for row in rows:
        label = _paper_link(row)
        meta_bits = [str(row["topic"] or "").strip(), str(row["identification"] or "").strip(), str(row["data"] or "").strip()]
        meta_bits = [bit for bit in meta_bits if bit and bit != "unknown"]
        suffix = f" — {' | '.join(meta_bits)}" if meta_bits else ""
        lines.append(f"- {label}{suffix}")
    lines.extend(["", "## Topics"])
    lines.extend(f"- [[{topic}]] ({len(papers)})" for topic, papers in sorted(entities["topics"].items()))
    lines.extend(["", "## Methods"])
    lines.extend(f"- [[{method}]] ({len(papers)})" for method, papers in sorted(entities["methods"].items()))
    lines.extend(["", "## Datasets"])
    lines.extend(f"- [[{dataset}]] ({len(papers)})" for dataset, papers in sorted(entities["datasets"].items()))
    lines.extend(["", "## Authors"])
    lines.extend(f"- [[{author}]] ({len(papers)})" for author, papers in sorted(entities["authors"].items()))
    out = vault_path / "index.md"
    write_text_atomic(out, render_entity_note("Index", lines[1:], {"title": "Index", "date_updated": iso_now()}))
    return out


def append_log_entry(vault_path: Path, title: str, body_lines: Iterable[str]) -> Path:
    out = vault_path / "log.md"
    entry_lines = [
        f"## {title}",
        "",
        f"- {iso_now()}",
    ]
    entry_lines.extend(f"- {line}" for line in body_lines)
    entry = "\n".join(entry_lines).strip()
    existing = out.read_text(encoding="utf-8").rstrip() if out.exists() else ""
    combined = f"{existing}\n\n{entry}".strip() if existing else entry
    write_text_atomic(out, combined)
    return out


def refresh_entity_notes(vault_path: Path, index: IndexStore) -> list[Path]:
    entities = _collect_entities(index)
    outputs: list[Path] = []

    for topic, papers in sorted(entities["topics"].items()):
        lines = [f"Topic: {topic}", "", "## Papers"]
        lines.extend(f"- {paper}" for paper in sorted(papers))
        out = entity_note_path(vault_path, "02 Topic Syntheses", topic)
        write_text_atomic(out, render_entity_note(topic, lines, {"title": topic, "date_updated": iso_now()}))
        outputs.append(out)

    for method, papers in sorted(entities["methods"].items()):
        lines = [f"Method: {method}", "", "## Papers"]
        lines.extend(f"- {paper}" for paper in sorted(papers))
        out = entity_note_path(vault_path, "03 Methods", method)
        write_text_atomic(out, render_entity_note(method, lines, {"title": method, "date_updated": iso_now()}))
        outputs.append(out)

    for dataset, papers in sorted(entities["datasets"].items()):
        lines = [f"Dataset: {dataset}", "", "## Papers"]
        lines.extend(f"- {paper}" for paper in sorted(papers))
        out = entity_note_path(vault_path, "04 Datasets", dataset)
        write_text_atomic(out, render_entity_note(dataset, lines, {"title": dataset, "date_updated": iso_now()}))
        outputs.append(out)

    for author, papers in sorted(entities["authors"].items()):
        lines = [f"Author: {author}", "", "## Papers"]
        lines.extend(f"- {paper}" for paper in sorted(papers))
        out = entity_note_path(vault_path, "05 Authors", author)
        write_text_atomic(out, render_entity_note(author, lines, {"title": author, "date_updated": iso_now()}))
        outputs.append(out)

    return outputs


def ensure_entity_stubs(vault_path: Path, index: IndexStore) -> list[Path]:
    entities = _collect_entities(index)
    outputs: list[Path] = []

    def _ensure(folder: str, name: str, count: int, kind: str) -> None:
        path = entity_note_path(vault_path, folder, name)
        if path.exists():
            return
        lines = [
            f"This {kind.lower()} note is a stub created from the current index.",
            "",
            "## Papers",
            f"- Source count: {count}",
        ]
        write_text_atomic(
            path,
            render_entity_note(
                name,
                lines,
                {"title": name, "entity_type": kind.lower(), "source_count": count, "date_updated": iso_now()},
            ),
        )
        outputs.append(path)

    for topic, papers in sorted(entities["topics"].items()):
        _ensure("02 Topic Syntheses", topic, len(papers), "Topic")
    for method, papers in sorted(entities["methods"].items()):
        _ensure("03 Methods", method, len(papers), "Method")
    for dataset, papers in sorted(entities["datasets"].items()):
        _ensure("04 Datasets", dataset, len(papers), "Dataset")
    for author, papers in sorted(entities["authors"].items()):
        _ensure("05 Authors", author, len(papers), "Author")
    return outputs


def lint_wiki(vault_path: Path, index: IndexStore) -> WikiHealthReport:
    entities = _collect_entities(index)
    missing: list[str] = []

    for folder, mapping in [
        ("02 Topic Syntheses", entities["topics"]),
        ("03 Methods", entities["methods"]),
        ("04 Datasets", entities["datasets"]),
        ("05 Authors", entities["authors"]),
    ]:
        for name in mapping:
            path = entity_note_path(vault_path, folder, name)
            if not path.exists():
                missing.append(str(path.relative_to(vault_path)))

    orphan_candidates: list[str] = []
    for row in index.all_papers():
        if not row["note_path"]:
            continue
        path = vault_path / row["note_path"]
        if path.exists() and "00 Inbox" in path.parts:
            orphan_candidates.append(str(path.relative_to(vault_path)))

    stale_candidates: list[str] = []
    threshold = datetime.now(timezone.utc) - timedelta(days=30)
    for row in index.all_papers():
        try:
            updated_at = datetime.fromisoformat(str(row["updated_at"]))
        except ValueError:
            continue
        if updated_at.tzinfo is None:
            updated_at = updated_at.replace(tzinfo=timezone.utc)
        if updated_at < threshold and row["note_path"]:
            stale_candidates.append(str((vault_path / row["note_path"]).relative_to(vault_path)))

    for row in index.all_papers():
        note_path = row["note_path"]
        if not note_path:
            continue
        full_path = vault_path / note_path
        if not full_path.exists():
            stale_candidates.append(str(Path(note_path)))
            continue
        text = full_path.read_text(encoding="utf-8")
        if "## Related Notes" not in text and "## Related" not in text:
            orphan_candidates.append(str(Path(note_path)))
    return WikiHealthReport(
        missing_entity_notes=missing,
        orphan_candidate_notes=orphan_candidates,
        stale_candidate_notes=stale_candidates,
    )

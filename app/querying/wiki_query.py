from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import logging
import re

from app.indexing.index_store import IndexStore
from app.notes.renderer import render_entity_note
from app.notes.writer import write_text_atomic
from app.notes.wiki_maintenance import append_log_entry
from app.providers.base import ChatMessage, LLMProvider
from app.utils.filenames import sanitize_filename
from app.utils.time_utils import iso_now


logger = logging.getLogger(__name__)


@dataclass(slots=True)
class QueryResult:
    answer_path: Path
    matched_notes: list[str]
    answer_text: str


def _score_row(question: str, row) -> int:
    haystack = " ".join(
        str(value or "")
        for value in [
            row["title"],
            row["topic"],
            row["subtopic"],
            row["identification"],
            row["data"],
            row["journal"],
            row["setting"],
        ]
    ).lower()
    score = 0
    for token in re.findall(r"[A-Za-z0-9]+", question.lower()):
        if token in haystack:
            score += 1
    return score


def _candidate_notes(index: IndexStore, question: str, limit: int = 5) -> list[Path]:
    rows = sorted(
        [row for row in index.all_papers() if row["note_path"]],
        key=lambda row: (_score_row(question, row), str(row["updated_at"])),
        reverse=True,
    )
    candidates = [Path(row["note_path"]) for row in rows if _score_row(question, row) > 0]
    return candidates[:limit]


def answer_query(
    vault_path: Path,
    index: IndexStore,
    provider: LLMProvider | None,
    prompt_text: str,
    question: str,
) -> QueryResult:
    candidates = _candidate_notes(index, question)
    note_texts: list[str] = []
    matched_links: list[str] = []

    for note_path in candidates:
        full_path = vault_path / note_path
        if not full_path.exists():
            continue
        note_texts.append(f"## Source: {note_path.stem}\n\n{full_path.read_text(encoding='utf-8')}")
        matched_links.append(note_path.stem)

    if provider is None:
        answer_text = "No LLM provider configured."
    else:
        prompt = prompt_text.format(
            question=question,
            sources="\n\n".join(note_texts),
        )
        logger.info("running wiki query against %s candidate notes", len(note_texts))
        raw = provider.chat(
            [
                ChatMessage(role="system", content="You answer using only the provided wiki notes."),
                ChatMessage(role="user", content=prompt),
            ]
        )
        answer_text = raw.strip()

    answer_name = f"{iso_now().split('T', 1)[0]} - Query - {sanitize_filename(question)}.md"
    answer_path = vault_path / "07 Open Questions" / answer_name
    write_text_atomic(
        answer_path,
        render_entity_note(
            f"Query: {question}",
            [
                f"Question: {question}",
                "",
                "## Answer",
                answer_text,
                "",
                "## Sources",
                *[f"- [[{link}]]" for link in matched_links],
            ],
            {"title": f"Query: {question}", "date_updated": iso_now()},
        ),
    )
    append_log_entry(
        vault_path,
        f"Query: {question}",
        [
            f"Answer note: {answer_path.name}",
            f"Matched notes: {', '.join(matched_links) or 'none'}",
        ],
    )
    return QueryResult(answer_path=answer_path, matched_notes=matched_links, answer_text=answer_text)

from __future__ import annotations

import json
from pathlib import Path

from app.indexing.index_store import IndexStore
from app.notes.templates import PromptStore
from app.providers.base import LLMProvider
from app.utils.filenames import entity_note_filename
from app.synthesis.common import collect_author_rows, synthesize_entity_note


def extract_authors(
    vault_path: Path,
    index: IndexStore,
    provider: LLMProvider | None = None,
    prompt_store: PromptStore | None = None,
) -> list[Path]:
    unique_authors: dict[str, list[str]] = {}
    for row in index.all_papers():
        try:
            author_list = json.loads(row["authors"] or "[]")
        except json.JSONDecodeError:
            author_list = []
        for author in author_list:
            cleaned = str(author).strip()
            if cleaned and cleaned != "unknown":
                unique_authors.setdefault(cleaned, []).append(row["note_path"] or "")

    outputs: list[Path] = []
    prompt_text = (prompt_store.read("author_synthesis_prompt.txt") if prompt_store else "Summarize the author using the existing vault.\n\nSources:\n{sources}")
    for author, notes in unique_authors.items():
        out = vault_path / "05 Authors" / entity_note_filename(author)
        rows = collect_author_rows(index, author)
        synthesize_entity_note(
            vault_path=vault_path,
            index=index,
            provider=provider,
            prompt_text=prompt_text,
            title=author,
            entity_label="Author",
            rows=rows,
            output_path=out,
            extra_context={"author": author},
        )
        outputs.append(out)
    return outputs

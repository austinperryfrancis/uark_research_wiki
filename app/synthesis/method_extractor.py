from __future__ import annotations

from pathlib import Path

from app.indexing.index_store import IndexStore
from app.notes.templates import PromptStore
from app.providers.base import LLMProvider
from app.utils.filenames import entity_note_filename
from app.synthesis.common import collect_entity_rows, synthesize_entity_note


def extract_methods(
    vault_path: Path,
    index: IndexStore,
    provider: LLMProvider | None = None,
    prompt_store: PromptStore | None = None,
) -> list[Path]:
    methods: dict[str, list[str]] = {}
    for row in index.all_papers():
        method = (row["identification"] or "").strip()
        if method and method != "unknown":
            methods.setdefault(method, []).append(row["note_path"] or "")
    outputs: list[Path] = []
    prompt_text = (prompt_store.read("method_synthesis_prompt.txt") if prompt_store else "Summarize how the method is used across the vault.\n\nSources:\n{sources}")
    for method, notes in methods.items():
        rows = collect_entity_rows(index, "identification", method)
        out = vault_path / "03 Methods" / entity_note_filename(method)
        synthesize_entity_note(
            vault_path=vault_path,
            index=index,
            provider=provider,
            prompt_text=prompt_text,
            title=method,
            entity_label="Method",
            rows=rows,
            output_path=out,
            extra_context={"method": method},
        )
        outputs.append(out)
    return outputs

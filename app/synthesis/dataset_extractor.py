from __future__ import annotations

from pathlib import Path

from app.indexing.index_store import IndexStore
from app.notes.templates import PromptStore
from app.providers.base import LLMProvider
from app.utils.filenames import entity_note_filename
from app.synthesis.common import collect_entity_rows, synthesize_entity_note


def extract_datasets(
    vault_path: Path,
    index: IndexStore,
    provider: LLMProvider | None = None,
    prompt_store: PromptStore | None = None,
) -> list[Path]:
    datasets: dict[str, list[str]] = {}
    for row in index.all_papers():
        dataset = (row["data"] or "").strip()
        if dataset and dataset != "unknown":
            datasets.setdefault(dataset, []).append(row["note_path"] or "")
    outputs: list[Path] = []
    prompt_text = (prompt_store.read("dataset_synthesis_prompt.txt") if prompt_store else "Summarize the dataset across the vault.\n\nSources:\n{sources}")
    for dataset, notes in datasets.items():
        out = vault_path / "04 Datasets" / entity_note_filename(dataset)
        rows = collect_entity_rows(index, "data", dataset)
        synthesize_entity_note(
            vault_path=vault_path,
            index=index,
            provider=provider,
            prompt_text=prompt_text,
            title=dataset,
            entity_label="Dataset",
            rows=rows,
            output_path=out,
            extra_context={"dataset": dataset},
        )
        outputs.append(out)
    return outputs

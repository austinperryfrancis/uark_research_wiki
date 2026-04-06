from __future__ import annotations

from pathlib import Path

from app.indexing.index_store import IndexStore
from app.utils.filenames import entity_note_filename
from app.providers.base import LLMProvider
from app.notes.templates import PromptStore
from app.synthesis.common import collect_entity_rows, synthesize_entity_note


def summarize_topic(
    vault_path: Path,
    index: IndexStore,
    topic: str,
    provider: LLMProvider | None = None,
    prompt_store: PromptStore | None = None,
) -> Path:
    rows = collect_entity_rows(index, "topic", topic)
    out = vault_path / "02 Topic Syntheses" / entity_note_filename(topic)
    prompt_text = (prompt_store.read("topic_synthesis_prompt.txt") if prompt_store else "Summarize the topic {title} using these source notes.\n\nSources:\n{sources}")
    return synthesize_entity_note(
        vault_path=vault_path,
        index=index,
        provider=provider,
        prompt_text=prompt_text,
        title=f"{topic} Literature Synthesis",
        entity_label="Topic",
        rows=rows,
        output_path=out,
        extra_context={"topic": topic},
    )

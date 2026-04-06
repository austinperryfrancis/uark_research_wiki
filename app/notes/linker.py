from __future__ import annotations

from pathlib import Path

from app.utils.filenames import entity_note_filename
from app.utils.text_utils import normalize_whitespace


def canonical_note_name(name: str) -> str:
    return normalize_whitespace(name)


def author_note_name(author: str) -> str:
    return canonical_note_name(author)


def topic_note_name(topic: str) -> str:
    return canonical_note_name(topic)


def method_note_name(method: str) -> str:
    return canonical_note_name(method)


def dataset_note_name(dataset: str) -> str:
    return canonical_note_name(dataset)


def entity_note_path(vault_path: Path, folder: str, name: str) -> Path:
    return vault_path / folder / entity_note_filename(name)

from __future__ import annotations

from pathlib import Path

from app.indexing.index_store import IndexStore
from app.notes.writer import write_text_atomic


def _base_yaml(title: str, filters: list[str], group_property: str | None = None) -> str:
    lines = ["filters:"]
    for expr in filters:
        lines.append(f"  - {expr!r}")
    lines.extend(
        [
            "views:",
            "  - type: table",
            f"    name: {title!r}",
        ]
    )
    if group_property:
        lines.extend(
            [
                "    groupBy:",
                f"      property: {group_property}",
                "      direction: DESC",
            ]
        )
    lines.extend(
        [
            "    order:",
            "      - file.name",
            "properties:",
            "  title:",
            "    displayName: Title",
            "  year:",
            "    displayName: Year",
            "  topic:",
            "    displayName: Topic",
            "  identification:",
            "    displayName: Identification",
        ]
    )
    return "\n".join(lines) + "\n"


def refresh_bases(vault_path: Path, index: IndexStore, bases_folder: str) -> None:
    out_dir = vault_path / bases_folder
    out_dir.mkdir(parents=True, exist_ok=True)
    write_text_atomic(
        out_dir / "All Papers.base",
        _base_yaml("All Papers", ['file.ext == "md"', 'file.folder != "99 Templates"']),
    )
    write_text_atomic(
        out_dir / "Papers by Topic.base",
        _base_yaml("Papers by Topic", ['file.ext == "md"', 'topic != "unknown"'], "topic"),
    )
    write_text_atomic(
        out_dir / "Papers by Dataset.base",
        _base_yaml("Papers by Dataset", ['file.ext == "md"', 'data != "unknown"'], "data"),
    )
    write_text_atomic(
        out_dir / "Papers by Identification.base",
        _base_yaml("Papers by Identification", ['file.ext == "md"', 'identification != "unknown"'], "identification"),
    )
    write_text_atomic(
        out_dir / "Recently Added Papers.base",
        _base_yaml("Recently Added Papers", ['file.ext == "md"', 'status == "inbox"']),
    )
    write_text_atomic(
        out_dir / "High Relevance Papers.base",
        _base_yaml("High Relevance Papers", ['file.ext == "md"', 'relevance_to_me != "unknown"']),
    )

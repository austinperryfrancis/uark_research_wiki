from __future__ import annotations

from pathlib import Path

from app.indexing.index_store import IndexStore
from app.notes.renderer import render_entity_note
from app.notes.writer import write_text_atomic
from app.notes.wiki_maintenance import append_log_entry, ensure_entity_stubs, refresh_index_page
from app.utils.time_utils import iso_now


def _write_hub(vault_path: Path, filename: str, title: str, lines: list[str]) -> None:
    content = render_entity_note(title, lines, {"title": title, "date_updated": iso_now()})
    write_text_atomic(vault_path / filename, content)


def refresh_navigation(vault_path: Path, index: IndexStore, bases_folder: str) -> None:
    refresh_index_page(vault_path, index)
    ensure_entity_stubs(vault_path, index)
    append_log_entry(
        vault_path,
        "Navigation Refresh",
        [
            "Navigation assets refreshed.",
            f"Updated at: {iso_now()}",
        ],
    )
    recent_rows = index.list_recent(limit=10)
    recent_lines = ["- [[01 Paper Notes]]", "", "## Recently Added Papers"]
    recent_lines.extend(
        f"- [[{Path(row['note_path']).stem}]]" if row["note_path"] else f"- {row['title']}"
        for row in recent_rows
    )
    _write_hub(vault_path, "Recently Added.md", "Recently Added", recent_lines)
    _write_hub(
        vault_path,
        "Literature Home.md",
        "Literature Home",
        [
            "- [[Topics Index]]",
            "- [[Methods Index]]",
            "- [[Datasets Index]]",
            "- [[Recently Added]]",
        ],
    )
    _write_hub(
        vault_path,
        "Topics Index.md",
        "Topics Index",
        ["Use this hub to browse topic notes under `02 Topic Syntheses`."],
    )
    _write_hub(
        vault_path,
        "Methods Index.md",
        "Methods Index",
        ["Use this hub to browse method notes under `03 Methods`."],
    )
    _write_hub(
        vault_path,
        "Datasets Index.md",
        "Datasets Index",
        ["Use this hub to browse dataset notes under `04 Datasets`."],
    )

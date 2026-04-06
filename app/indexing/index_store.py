from __future__ import annotations

import json
import logging
import sqlite3
from dataclasses import asdict
from pathlib import Path

from app.indexing.migrations import SCHEMA_SQL
from app.models import IngestionStatus, PaperMetadata
from app.utils.time_utils import iso_now


logger = logging.getLogger(__name__)


class IndexStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA_SQL)

    def log_event(self, event_type: str, message: str, source_hash: str | None = None) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO events (source_hash, event_type, message, created_at) VALUES (?, ?, ?, ?)",
                (source_hash, event_type, message, iso_now()),
            )

    def get_by_hash(self, source_hash: str) -> sqlite3.Row | None:
        with self._connect() as conn:
            return conn.execute("SELECT * FROM papers WHERE source_hash = ?", (source_hash,)).fetchone()

    def upsert_paper(
        self,
        metadata: PaperMetadata,
        source_pdf: str,
        note_path: str | None,
        status: IngestionStatus,
        error: str | None = None,
    ) -> None:
        payload = asdict(metadata)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO papers (
                    source_hash, source_pdf, original_filename, note_path, status, title, authors, year,
                    journal, topic, subtopic, identification, data, setting, confidence, extraction_method,
                    error, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(source_hash) DO UPDATE SET
                    source_pdf=excluded.source_pdf,
                    original_filename=excluded.original_filename,
                    note_path=excluded.note_path,
                    status=excluded.status,
                    title=excluded.title,
                    authors=excluded.authors,
                    year=excluded.year,
                    journal=excluded.journal,
                    topic=excluded.topic,
                    subtopic=excluded.subtopic,
                    identification=excluded.identification,
                    data=excluded.data,
                    setting=excluded.setting,
                    confidence=excluded.confidence,
                    extraction_method=excluded.extraction_method,
                    error=excluded.error,
                    updated_at=excluded.updated_at
                """,
                (
                    metadata.source_hash,
                    source_pdf,
                    source_pdf,
                    note_path,
                    status.value,
                    payload["title"],
                    json.dumps(payload["authors"], ensure_ascii=False),
                    payload["year"],
                    payload["journal"],
                    payload["topic"],
                    payload["subtopic"],
                    payload["identification"],
                    payload["data"],
                    payload["setting"],
                    payload["confidence"],
                    payload["extraction_method"],
                    error,
                    payload["date_added"] or iso_now(),
                    payload["last_updated"] or iso_now(),
                ),
            )

    def list_recent(self, limit: int = 20) -> list[sqlite3.Row]:
        with self._connect() as conn:
            return conn.execute(
                "SELECT * FROM papers WHERE status = ? ORDER BY updated_at DESC LIMIT ?",
                (IngestionStatus.SUCCESS.value, limit),
            ).fetchall()

    def all_papers(self) -> list[sqlite3.Row]:
        with self._connect() as conn:
            return conn.execute("SELECT * FROM papers ORDER BY updated_at DESC").fetchall()

    def rebuild_from_notes(self, note_rows: list[dict[str, object]]) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM papers")
            for row in note_rows:
                conn.execute(
                    """
                    INSERT INTO papers (
                        source_hash, source_pdf, original_filename, note_path, status, title, authors, year,
                        journal, topic, subtopic, identification, data, setting, confidence, extraction_method,
                        error, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        row["source_hash"],
                        row["source_pdf"],
                        row["original_filename"],
                        row["note_path"],
                        row["status"],
                        row["title"],
                        json.dumps(row.get("authors", []), ensure_ascii=False),
                        row.get("year"),
                        row.get("journal"),
                        row.get("topic"),
                        row.get("subtopic"),
                        row.get("identification"),
                        row.get("data"),
                        row.get("setting"),
                        row.get("confidence"),
                        row.get("extraction_method"),
                        row.get("error"),
                        row.get("created_at"),
                        row.get("updated_at"),
                    ),
                )

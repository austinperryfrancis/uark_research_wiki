from __future__ import annotations

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS papers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_hash TEXT NOT NULL UNIQUE,
    source_pdf TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    note_path TEXT,
    status TEXT NOT NULL,
    title TEXT,
    authors TEXT,
    year INTEGER,
    journal TEXT,
    topic TEXT,
    subtopic TEXT,
    identification TEXT,
    data TEXT,
    setting TEXT,
    confidence TEXT,
    extraction_method TEXT,
    error TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_hash TEXT,
    event_type TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

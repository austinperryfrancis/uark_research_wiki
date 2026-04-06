from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class IngestionStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    DUPLICATE = "duplicate"
    FAILED = "failed"


class ConfidenceLevel(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"


@dataclass(slots=True)
class PaperMetadata:
    title: str = "Unknown Title"
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    journal: str = "unknown"
    topic: str = "unknown"
    subtopic: str = "unknown"
    question: str = "unknown"
    identification: str = "unknown"
    data: str = "unknown"
    setting: str = "unknown"
    main_finding: str = "unknown"
    contribution: str = "unknown"
    weaknesses: str = "unknown"
    relevance_to_me: str = "unknown"
    tags: list[str] = field(default_factory=list)
    status: str = "inbox"
    source_pdf: str = ""
    source_hash: str = ""
    extraction_method: str = "unknown"
    confidence: str = ConfidenceLevel.UNKNOWN.value
    date_added: str = ""
    last_updated: str = ""

    def to_frontmatter(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "authors": self.authors,
            "year": self.year,
            "journal": self.journal,
            "topic": self.topic,
            "subtopic": self.subtopic,
            "question": self.question,
            "identification": self.identification,
            "data": self.data,
            "setting": self.setting,
            "main_finding": self.main_finding,
            "contribution": self.contribution,
            "weaknesses": self.weaknesses,
            "relevance_to_me": self.relevance_to_me,
            "tags": self.tags,
            "status": self.status,
            "source_pdf": self.source_pdf,
            "source_hash": self.source_hash,
            "extraction_method": self.extraction_method,
            "confidence": self.confidence,
            "date_added": self.date_added,
            "last_updated": self.last_updated,
        }


@dataclass(slots=True)
class AnalysisResult:
    one_paragraph_summary: str = ""
    research_question: str = ""
    motivation_and_literature_context: str = ""
    data_and_sample: str = ""
    identification_strategy: str = ""
    main_findings: str = ""
    contribution: str = ""
    best_critiques: str = ""
    author_likely_defense: str = ""
    relevance_to_my_research: str = ""
    memorable_details: str = ""
    related_notes: list[str] = field(default_factory=list)
    theme_tags: list[str] = field(default_factory=list)


@dataclass(slots=True)
class IngestionResult:
    status: IngestionStatus
    source_pdf: str
    source_hash: str
    note_path: str | None = None
    error: str | None = None

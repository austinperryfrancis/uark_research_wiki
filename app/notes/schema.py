from __future__ import annotations

from dataclasses import dataclass, field

from app.models import AnalysisResult, PaperMetadata


@dataclass(slots=True)
class PaperNote:
    metadata: PaperMetadata
    analysis: AnalysisResult
    related_notes: list[str] = field(default_factory=list)

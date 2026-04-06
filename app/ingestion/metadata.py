from __future__ import annotations

import json
import logging
from pathlib import Path

from app.models import AnalysisResult, PaperMetadata
from app.providers.base import ChatMessage, LLMProvider
from app.utils.tags import merge_tags, normalize_tag, structural_tags
from app.utils.text_utils import (
    extract_front_matter_excerpt,
    extract_json_object,
    extract_title_from_text,
    split_into_chunks,
    split_related_notes,
)
from app.utils.time_utils import iso_now, iso_today


logger = logging.getLogger(__name__)


def _fallback_metadata(pdf_path: Path, text: str, source_hash: str, extractor_name: str) -> PaperMetadata:
    title = extract_title_from_text(text) if text else pdf_path.stem
    topic = "unknown"
    subtopic = "unknown"
    identification = "unknown"
    data = "unknown"
    return PaperMetadata(
        title=title,
        authors=[],
        year=None,
        journal="unknown",
        topic=topic,
        subtopic=subtopic,
        question="unknown",
        identification=identification,
        data=data,
        setting="unknown",
        main_finding="unknown",
        contribution="unknown",
        weaknesses="unknown",
        relevance_to_me="unknown",
        tags=merge_tags(
            ["finance", "paper-note"],
            structural_tags(topic, subtopic, identification, data),
        ),
        status="inbox",
        source_pdf=pdf_path.name,
        source_hash=source_hash,
        extraction_method=extractor_name,
        confidence="unknown",
        date_added=iso_today(),
        last_updated=iso_now(),
    )


def extract_metadata(
    provider: LLMProvider | None,
    prompt_text: str,
    pdf_path: Path,
    text: str,
    source_hash: str,
    extractor_name: str,
) -> PaperMetadata:
    fallback = _fallback_metadata(pdf_path, text, source_hash, extractor_name)
    if provider is None or not text.strip():
        return fallback

    excerpt = extract_front_matter_excerpt(text, max_chars=12000)
    logger.info("metadata excerpt length for %s: %s", pdf_path.name, len(excerpt))
    prompt = prompt_text.format(
        filename=pdf_path.name,
        source_hash=source_hash,
        text=excerpt,
    )
    try:
        raw = provider.chat(
            [
                ChatMessage(role="system", content="You extract structured metadata from finance research papers."),
                ChatMessage(role="user", content=prompt),
            ]
        )
        data = extract_json_object(raw)
    except Exception as exc:  # noqa: BLE001
        logger.warning("metadata extraction failed for %s: %s", pdf_path, exc)
        return fallback

    metadata = PaperMetadata(
        title=str(data.get("title") or fallback.title),
        authors=[str(item).strip() for item in data.get("authors", []) if str(item).strip()],
        year=int(data["year"]) if str(data.get("year", "")).isdigit() else None,
        journal=str(data.get("journal") or "unknown"),
        topic=str(data.get("topic") or "unknown"),
        subtopic=str(data.get("subtopic") or "unknown"),
        question=str(data.get("question") or "unknown"),
        identification=str(data.get("identification") or "unknown"),
        data=str(data.get("data") or "unknown"),
        setting=str(data.get("setting") or "unknown"),
        main_finding=str(data.get("main_finding") or "unknown"),
        contribution=str(data.get("contribution") or "unknown"),
        weaknesses=str(data.get("weaknesses") or "unknown"),
        relevance_to_me=str(data.get("relevance_to_me") or "unknown"),
        tags=[str(item).strip() for item in data.get("tags", []) if str(item).strip()] or fallback.tags,
        status=str(data.get("status") or "inbox"),
        source_pdf=pdf_path.name,
        source_hash=source_hash,
        extraction_method=extractor_name,
        confidence=str(data.get("confidence") or "medium"),
        date_added=str(data.get("date_added") or iso_today()),
        last_updated=iso_now(),
    )
    metadata.tags = merge_tags(
        metadata.tags,
        structural_tags(metadata.topic, metadata.subtopic, metadata.identification, metadata.data),
    )
    return metadata


def _summarize_chunk(
    provider: LLMProvider,
    prompt_text: str,
    metadata: PaperMetadata,
    chunk_text: str,
    chunk_index: int,
    chunk_total: int,
) -> dict[str, object]:
    prompt = prompt_text.format(
        metadata=json.dumps(metadata.to_frontmatter(), ensure_ascii=False),
        chunk_index=chunk_index + 1,
        chunk_total=chunk_total,
        text=chunk_text,
    )
    raw = provider.chat(
        [
            ChatMessage(role="system", content="You summarize a section of a finance paper with high fidelity."),
            ChatMessage(role="user", content=prompt),
        ]
    )
    data = extract_json_object(raw)
    data["chunk_index"] = chunk_index + 1
    data["chunk_total"] = chunk_total
    return data


def analyze_paper(
    provider: LLMProvider | None,
    chunk_prompt_text: str,
    final_prompt_text: str,
    metadata: PaperMetadata,
    text: str,
) -> AnalysisResult:
    if provider is None or not text.strip():
        return AnalysisResult(
            one_paragraph_summary=metadata.main_finding if metadata.main_finding != "unknown" else "",
            research_question=metadata.question,
            data_and_sample=metadata.data,
            identification_strategy=metadata.identification,
            main_findings=metadata.main_finding,
            contribution=metadata.contribution,
            best_critiques=metadata.weaknesses,
            author_likely_defense="unknown",
            relevance_to_my_research=metadata.relevance_to_me,
            memorable_details="",
            related_notes=[],
            theme_tags=metadata.tags,
        )

    try:
        chunks = split_into_chunks(text, chunk_size=18000, overlap_chars=1500)
        chunk_summaries = [
            _summarize_chunk(provider, chunk_prompt_text, metadata, chunk_text, idx, len(chunks))
            for idx, chunk_text in enumerate(chunks)
        ]
        final_prompt = final_prompt_text.format(
            metadata=json.dumps(metadata.to_frontmatter(), ensure_ascii=False),
            chunk_summaries=json.dumps(chunk_summaries, ensure_ascii=False),
        )
        raw = provider.chat(
            [
                ChatMessage(role="system", content="You write sharp, seminar-quality finance literature notes."),
                ChatMessage(role="user", content=final_prompt),
            ]
        )
        data = extract_json_object(raw)
    except Exception as exc:  # noqa: BLE001
        logger.warning("analysis failed for %s: %s", metadata.title, exc)
        return AnalysisResult()

    return AnalysisResult(
        one_paragraph_summary=str(data.get("one_paragraph_summary", "")).strip(),
        research_question=str(data.get("research_question", "")).strip(),
        motivation_and_literature_context=str(data.get("motivation_and_literature_context", "")).strip(),
        data_and_sample=str(data.get("data_and_sample", "")).strip(),
        identification_strategy=str(data.get("identification_strategy", "")).strip(),
        main_findings=str(data.get("main_findings", "")).strip(),
        contribution=str(data.get("contribution", "")).strip(),
        best_critiques=str(data.get("best_critiques", "")).strip(),
        author_likely_defense=str(data.get("author_likely_defense", "")).strip(),
        relevance_to_my_research=str(data.get("relevance_to_my_research", "")).strip(),
        memorable_details=str(data.get("memorable_details", "")).strip(),
        related_notes=split_related_notes(data.get("related_notes", [])),
        theme_tags=[normalize_tag(str(item)) for item in data.get("theme_tags", []) if str(item).strip()],
    )

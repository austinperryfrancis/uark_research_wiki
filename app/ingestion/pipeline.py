from __future__ import annotations

import logging
from pathlib import Path

from app.config import AppConfig
from app.ingestion.file_utils import is_pdf, move_file
from app.ingestion.metadata import analyze_paper, extract_metadata
from app.ingestion.pdf_reader import build_pdf_extractor
from app.indexing.index_store import IndexStore
from app.models import IngestionResult, IngestionStatus, PaperMetadata
from app.notes.bases_generator import refresh_bases
from app.notes.navigation import refresh_navigation
from app.notes.renderer import render_paper_note
from app.notes.templates import PromptStore
from app.notes.writer import write_text_atomic
from app.notes.wiki_maintenance import append_log_entry
from app.providers import build_provider
from app.utils.filenames import paper_note_filename
from app.utils.hashing import sha256_file
from app.utils.tags import merge_tags, structural_tags
from app.utils.time_utils import iso_now, iso_today
from app.utils.text_utils import normalize_whitespace


logger = logging.getLogger(__name__)


def _choose_output_folder(config: AppConfig) -> Path:
    return config.vault_path / config.default_output_folder


def _paper_note_path(config: AppConfig, metadata: PaperMetadata) -> Path:
    return _choose_output_folder(config) / paper_note_filename(metadata.year, metadata.title)


def ingest_pdf(
    pdf_path: Path,
    config: AppConfig,
    index: IndexStore,
    prompt_store: PromptStore,
    dry_run: bool = False,
    force_reprocess: bool = False,
) -> IngestionResult:
    if not is_pdf(pdf_path):
        return IngestionResult(status=IngestionStatus.FAILED, source_pdf=str(pdf_path), source_hash="", error="not a pdf")

    logger.info("starting ingest for %s", pdf_path)
    provider = build_provider(config.provider)
    extractor = build_pdf_extractor(
        config.extraction_backend,
        config.ocr_api_url,
        config.ocr_model_name,
        config.ocr_timeout_seconds,
        config.ocr_scale,
        config.ocr_max_concurrent_requests,
        config.ocr_page_batch_size,
    )
    source_hash = sha256_file(pdf_path)
    logger.info("computed sha256 hash %s for %s", source_hash, pdf_path.name)
    existing = index.get_by_hash(source_hash)
    if existing and existing["status"] == IngestionStatus.SUCCESS.value and not force_reprocess:
        index.log_event("duplicate", f"Duplicate skipped: {pdf_path.name}", source_hash)
        if not dry_run:
            move_file(pdf_path, config.processed_path)
        return IngestionResult(
            status=IngestionStatus.DUPLICATE,
            source_pdf=str(pdf_path),
            source_hash=source_hash,
            note_path=existing["note_path"],
        )

    processing_path = pdf_path
    if not dry_run:
        logger.info("moving source PDF to processing folder")
        processing_path = move_file(pdf_path, config.processing_path)

    index.log_event("processing", f"Processing started for {processing_path.name}", source_hash)
    try:
        logger.info("extracting text using backend %s", config.extraction_backend)
        extraction = extractor.extract(processing_path)
        logger.info("extracted %s characters from OCR/text layer", len(extraction.text))
        logger.info("loading metadata prompt and running metadata extraction")
        metadata = extract_metadata(
            provider=provider,
            prompt_text=prompt_store.read("metadata_prompt.txt"),
            pdf_path=processing_path,
            text=extraction.text,
            source_hash=source_hash,
            extractor_name=extraction.extractor,
        )
        logger.info("loading analysis prompts and running chunked synthesis")
        analysis = analyze_paper(
            provider=provider,
            chunk_prompt_text=prompt_store.read("chunk_summary_prompt.txt"),
            final_prompt_text=prompt_store.read("paper_analysis_prompt.txt"),
            metadata=metadata,
            text=extraction.text,
        )
        metadata.tags = merge_tags(
            metadata.tags,
            analysis.theme_tags,
            structural_tags(metadata.topic, metadata.subtopic, metadata.identification, metadata.data),
        )
        note_path = _paper_note_path(config, metadata)
        logger.info("rendering note to %s", note_path)
        note_content = render_paper_note(
            metadata=metadata,
            analysis=analysis,
            note_name=note_path.name,
            related_links=analysis.related_notes,
        )
        if not dry_run:
            write_text_atomic(note_path, note_content)
            logger.info("wrote note successfully")
        status = IngestionStatus.SUCCESS
        note_rel = str(note_path.relative_to(config.vault_path)) if note_path.is_absolute() else str(note_path)
        index.upsert_paper(metadata, processing_path.name, note_rel, status)
        index.log_event("success", f"Paper ingested: {metadata.title}", source_hash)
        if not dry_run:
            move_file(processing_path, config.processed_path)
            append_log_entry(
                config.vault_path,
                f"Ingested: {metadata.title}",
                [
                    f"Source PDF: {processing_path.name}",
                    f"Note: {note_rel}",
                    f"Topic: {metadata.topic}",
                    f"Method: {metadata.identification}",
                    f"Dataset: {metadata.data}",
                ],
            )
            refresh_navigation(config.vault_path, index, config.bases_output_folder)
            refresh_bases(config.vault_path, index, config.bases_output_folder)
            logger.info("moved source PDF to processed folder and refreshed navigation")
        return IngestionResult(status=status, source_pdf=str(pdf_path), source_hash=source_hash, note_path=str(note_path))
    except Exception as exc:  # noqa: BLE001
        logger.exception("ingestion failed for %s", pdf_path)
        index.log_event("failed", str(exc), source_hash)
        fallback_meta = PaperMetadata(
            title=normalize_whitespace(pdf_path.stem) or "Unknown Title",
            authors=[],
            year=None,
            journal="unknown",
            topic="unknown",
            subtopic="unknown",
            question="unknown",
            identification="unknown",
            data="unknown",
            setting="unknown",
            main_finding="unknown",
            contribution="unknown",
            weaknesses="unknown",
            relevance_to_me="unknown",
            tags=["finance", "paper-note"],
            status="failed",
            source_pdf=processing_path.name,
            source_hash=source_hash,
            extraction_method=extractor.name,
            confidence="low",
            date_added=iso_today(),
            last_updated=iso_now(),
        )
        if not dry_run:
            index.upsert_paper(fallback_meta, processing_path.name, None, IngestionStatus.FAILED, error=str(exc))
            append_log_entry(
                config.vault_path,
                f"Failed ingest: {processing_path.name}",
                [f"Error: {exc}"],
            )
            move_file(processing_path, config.failed_path)
            logger.info("moved source PDF to failed folder")
        return IngestionResult(status=IngestionStatus.FAILED, source_pdf=str(pdf_path), source_hash=source_hash, error=str(exc))


def ingest_folder(
    folder_path: Path,
    config: AppConfig,
    index: IndexStore,
    prompt_store: PromptStore,
    dry_run: bool = False,
    force_reprocess: bool = False,
) -> list[IngestionResult]:
    results: list[IngestionResult] = []
    for pdf_path in sorted(folder_path.glob("*.pdf")):
        results.append(
            ingest_pdf(
                pdf_path,
                config=config,
                index=index,
                prompt_store=prompt_store,
                dry_run=dry_run,
                force_reprocess=force_reprocess,
            )
        )
    return results


def rebuild_index(config: AppConfig, index: IndexStore) -> None:
    rows = []
    for note_path in config.vault_path.rglob("*.md"):
        if note_path.parts and len(note_path.parts) >= 2 and note_path.parts[-2] == "99 Templates":
            continue
        text = note_path.read_text(encoding="utf-8")
        frontmatter = _parse_frontmatter(text)
        if not frontmatter or not frontmatter.get("source_hash"):
            continue
        rows.append(
            {
                "source_hash": frontmatter.get("source_hash", note_path.stem),
                "source_pdf": frontmatter.get("source_pdf", ""),
                "original_filename": frontmatter.get("source_pdf", ""),
                "note_path": str(note_path.relative_to(config.vault_path)),
                "status": frontmatter.get("status", "inbox"),
                "title": frontmatter.get("title", note_path.stem),
                "authors": frontmatter.get("authors", []),
                "year": frontmatter.get("year"),
                "journal": frontmatter.get("journal"),
                "topic": frontmatter.get("topic"),
                "subtopic": frontmatter.get("subtopic"),
                "identification": frontmatter.get("identification"),
                "data": frontmatter.get("data"),
                "setting": frontmatter.get("setting"),
                "confidence": frontmatter.get("confidence"),
                "extraction_method": frontmatter.get("extraction_method"),
                "error": None,
                "created_at": frontmatter.get("date_added", iso_now()),
                "updated_at": frontmatter.get("last_updated", iso_now()),
            }
        )
    index.rebuild_from_notes(rows)


def _parse_frontmatter(text: str) -> dict[str, object]:
    if not text.startswith("---"):
        return {}
    try:
        _, fm_text, _ = text.split("---", 2)
        import yaml

        return yaml.safe_load(fm_text) or {}
    except Exception:  # noqa: BLE001
        return {}

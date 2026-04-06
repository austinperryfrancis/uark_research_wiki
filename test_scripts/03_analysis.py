from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import json
import logging
import sys

from app.ingestion.metadata import analyze_paper
from app.models import PaperMetadata
from test_scripts._common import ARTIFACTS_DIR, build_parser, load_runtime, save_json


def main() -> int:
    args = build_parser("Run paper analysis from markdown + metadata").parse_args()
    _, prompt_store, provider, _ = load_runtime(args.config)

    if args.input:
        input_path = Path(args.input)
    elif args.pdf:
        input_path = ARTIFACTS_DIR / f"{Path(args.pdf).stem}.md"
    else:
        raise FileNotFoundError("Pass --input path/to/extracted.md or --pdf path/to/paper.pdf")

    if args.metadata:
        metadata_path = Path(args.metadata)
    elif args.pdf:
        metadata_path = ARTIFACTS_DIR / f"{Path(args.pdf).stem}.metadata.json"
    else:
        raise FileNotFoundError("Pass --metadata path/to/metadata.json or --pdf path/to/paper.pdf")

    text = input_path.read_text(encoding="utf-8")
    metadata_dict = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata = PaperMetadata(
        title=str(metadata_dict.get("title", "Unknown Title")),
        authors=[str(x) for x in metadata_dict.get("authors", [])],
        year=metadata_dict.get("year"),
        journal=str(metadata_dict.get("journal", "unknown")),
        topic=str(metadata_dict.get("topic", "unknown")),
        subtopic=str(metadata_dict.get("subtopic", "unknown")),
        question=str(metadata_dict.get("question", "unknown")),
        identification=str(metadata_dict.get("identification", "unknown")),
        data=str(metadata_dict.get("data", "unknown")),
        setting=str(metadata_dict.get("setting", "unknown")),
        main_finding=str(metadata_dict.get("main_finding", "unknown")),
        contribution=str(metadata_dict.get("contribution", "unknown")),
        weaknesses=str(metadata_dict.get("weaknesses", "unknown")),
        relevance_to_me=str(metadata_dict.get("relevance_to_me", "unknown")),
        tags=[str(x) for x in metadata_dict.get("tags", [])],
        status=str(metadata_dict.get("status", "inbox")),
        source_pdf=str(metadata_dict.get("source_pdf", "")),
        source_hash=str(metadata_dict.get("source_hash", "")),
        extraction_method=str(metadata_dict.get("extraction_method", "test-script")),
        confidence=str(metadata_dict.get("confidence", "unknown")),
        date_added=str(metadata_dict.get("date_added", "")),
        last_updated=str(metadata_dict.get("last_updated", "")),
    )

    logging.info("stage 3: analysis")
    analysis = analyze_paper(
        provider=provider,
        chunk_prompt_text=prompt_store.read("chunk_summary_prompt.txt"),
        final_prompt_text=prompt_store.read("paper_analysis_prompt.txt"),
        metadata=metadata,
        text=text,
    )
    out = Path(args.output) if args.output else ARTIFACTS_DIR / f"{input_path.stem}.analysis.json"
    save_json(out, asdict(analysis))
    logging.info("wrote analysis json: %s", out)
    logging.info("summary: %s", analysis.one_paragraph_summary[:200])
    logging.info("theme tags: %s", analysis.theme_tags)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

from pathlib import Path
import logging
import sys

from test_scripts._common import ARTIFACTS_DIR, build_parser, load_runtime, save_json
from app.ingestion.metadata import extract_metadata
from app.utils.hashing import sha256_file


def main() -> int:
    args = build_parser("Extract metadata from markdown").parse_args()
    config, prompt_store, provider, _ = load_runtime(args.config)
    pdf_path = Path(args.pdf) if args.pdf else None
    if args.input:
        input_path = Path(args.input)
    elif pdf_path:
        input_path = ARTIFACTS_DIR / f"{pdf_path.stem}.md"
    else:
        raise FileNotFoundError("Pass --input path/to/extracted.md or --pdf path/to/paper.pdf")
    text = input_path.read_text(encoding="utf-8")
    if pdf_path is not None and pdf_path.exists():
        source_pdf = pdf_path.name
        source_hash = sha256_file(pdf_path)
    else:
        source_pdf = f"{input_path.stem}.pdf"
        source_hash = "unknown"

    logging.info("stage 2: markdown -> metadata")
    logging.info("input markdown: %s", input_path)

    metadata = extract_metadata(
        provider=provider,
        prompt_text=prompt_store.read("metadata_prompt.txt"),
        pdf_path=input_path,
        text=text,
        source_hash=source_hash,
        extractor_name="test-script",
    )
    metadata.source_pdf = source_pdf
    metadata.source_hash = source_hash
    out = Path(args.output) if args.output else ARTIFACTS_DIR / f"{input_path.stem}.metadata.json"
    save_json(out, metadata.to_frontmatter())
    logging.info("wrote metadata json: %s", out)
    logging.info("title: %s", metadata.title)
    logging.info("tags: %s", metadata.tags)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

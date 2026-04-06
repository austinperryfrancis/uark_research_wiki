from __future__ import annotations

from pathlib import Path
import logging
import sys

from app.ingestion.pipeline import ingest_pdf
from test_scripts._common import ARTIFACTS_DIR, build_parser, load_runtime, resolve_pdf_path


def main() -> int:
    args = build_parser("Run the full pipeline on one PDF").parse_args()
    config, prompt_store, _, index = load_runtime(args.config)
    pdf_path = resolve_pdf_path(config, args.pdf)

    logging.info("stage 4: full pipeline")
    logging.info("input pdf: %s", pdf_path)

    result = ingest_pdf(pdf_path, config=config, index=index, prompt_store=prompt_store, dry_run=args.dry_run)
    logging.info("status: %s", result.status)
    logging.info("note path: %s", result.note_path)
    logging.info("error: %s", result.error)
    return 0 if result.error is None else 2


if __name__ == "__main__":
    raise SystemExit(main())

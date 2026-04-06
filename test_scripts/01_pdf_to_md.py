from __future__ import annotations

from pathlib import Path
import logging
import sys

from test_scripts._common import ARTIFACTS_DIR, build_parser, load_runtime, resolve_pdf_path, read_pdf_text, save_text


def main() -> int:
    args = build_parser("Extract one PDF to Markdown").parse_args()
    config, _, _, _ = load_runtime(args.config)
    pdf_path = resolve_pdf_path(config, args.pdf)

    logging.info("stage 1: pdf -> markdown")
    logging.info("input pdf: %s", pdf_path)

    result = read_pdf_text(pdf_path, config)
    out = Path(args.output) if args.output else ARTIFACTS_DIR / f"{pdf_path.stem}.md"
    save_text(out, result.text)
    logging.info("extractor: %s", result.extractor)
    logging.info("wrote markdown: %s", out)
    logging.info("characters: %s", len(result.text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

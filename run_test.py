from __future__ import annotations

import argparse
import logging
from pathlib import Path
import sys

import requests

from app.config import load_config
from app.indexing.index_store import IndexStore
from app.ingestion.pipeline import ingest_pdf
from app.logging_setup import configure_logging
from app.notes.templates import PromptStore


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a single ingestion smoke test.")
    parser.add_argument("--config", default="config.yaml", help="Path to config.yaml")
    parser.add_argument("--pdf", default=None, help="PDF to ingest. Defaults to the first PDF in incoming/")
    parser.add_argument("--dry-run", action="store_true", help="Run without writing notes or moving files")
    return parser.parse_args()


def _check_ollama(config) -> None:
    api_url = config.ocr_api_url.rstrip("/")
    if "/v1/chat/completions" in api_url:
        root = api_url.split("/v1/chat/completions", 1)[0]
    else:
        root = api_url.rsplit("/", 1)[0]
    version = requests.get(f"{root}/api/version", timeout=10)
    version.raise_for_status()
    logging.info("ollama version: %s", version.json())
    tags = requests.get(f"{root}/api/tags", timeout=10)
    tags.raise_for_status()
    data = tags.json()
    models = [str(model.get("name", "")) for model in data.get("models", []) if model.get("name")]
    logging.info("available ollama models: %s", models)
    if config.extraction_backend.lower() == "glm_ocr" and config.ocr_model_name not in models:
        raise RuntimeError(f"OCR model not loaded: {config.ocr_model_name}")


def main() -> int:
    args = _parse_args()
    config = load_config(args.config)
    config.ensure_directories()
    configure_logging(config.logs_path, config.log_level)
    logging.info("loaded config from %s", args.config)
    logging.info("vault: %s", config.vault_path)
    logging.info("incoming: %s", config.incoming_path)
    logging.info("ocr backend: %s", config.extraction_backend)
    logging.info("ocr model: %s", config.ocr_model_name)
    logging.info("ocr api url: %s", config.ocr_api_url)

    _check_ollama(config)

    pdf_path = Path(args.pdf) if args.pdf else next(config.incoming_path.glob("*.pdf"), None)
    if pdf_path is None:
        logging.error("no PDF found. Put one in incoming/ or pass --pdf")
        return 1
    if not pdf_path.exists():
        logging.error("pdf not found: %s", pdf_path)
        return 1

    logging.info("test PDF: %s", pdf_path)
    index = IndexStore(config.sqlite_db_path)
    prompt_store = PromptStore(config.root_path / "prompts")
    result = ingest_pdf(pdf_path, config=config, index=index, prompt_store=prompt_store, dry_run=args.dry_run)
    logging.info("result status: %s", result.status)
    logging.info("result note path: %s", result.note_path)
    logging.info("result error: %s", result.error)
    return 0 if result.error is None else 2


if __name__ == "__main__":
    raise SystemExit(main())

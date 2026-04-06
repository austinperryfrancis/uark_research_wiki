from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from dataclasses import asdict

from app.config import load_config
from app.indexing.index_store import IndexStore
from app.ingestion.metadata import analyze_paper, extract_metadata
from app.ingestion.pdf_reader import build_pdf_extractor
from app.logging_setup import configure_logging
from app.notes.templates import PromptStore
from app.providers import build_provider
from app.utils.hashing import sha256_file


ARTIFACTS_DIR = Path("test_scripts") / "artifacts"
INPUT_DIR = Path("test_scripts") / "input"


def build_parser(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--pdf", default=None)
    parser.add_argument("--input", default=None)
    parser.add_argument("--metadata", default=None)
    parser.add_argument("--output", default=None)
    parser.add_argument("--dry-run", action="store_true")
    return parser


def load_runtime(config_path: str):
    config = load_config(config_path)
    config.ensure_directories()
    configure_logging(config.logs_path, config.log_level)
    prompt_store = PromptStore(config.root_path / "prompts")
    provider = build_provider(config.provider)
    index = IndexStore(config.sqlite_db_path)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    return config, prompt_store, provider, index


def read_pdf_text(pdf_path: Path, config):
    extractor = build_pdf_extractor(
        config.extraction_backend,
        config.ocr_api_url,
        config.ocr_model_name,
        config.ocr_timeout_seconds,
        config.ocr_scale,
        config.ocr_max_concurrent_requests,
    )
    result = extractor.extract(pdf_path)
    return result


def save_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def save_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(payload, "__dataclass_fields__"):
        payload = asdict(payload)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def resolve_pdf_path(config, pdf_arg: str | None) -> Path:
    if pdf_arg:
        return Path(pdf_arg)
    pdfs = sorted(INPUT_DIR.glob("*.pdf"))
    if not pdfs:
        raise FileNotFoundError("No PDF found in test_scripts/input/")
    return pdfs[0]

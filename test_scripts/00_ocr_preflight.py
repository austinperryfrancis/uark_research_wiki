from __future__ import annotations

import argparse
import logging
import sys

import requests

from test_scripts._common import load_runtime


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Verify GLM-OCR SDK and endpoint availability.")
    parser.add_argument("--config", default="config.yaml")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    config, _, _, _ = load_runtime(args.config)

    api_url = config.ocr_api_url.rstrip("/")
    if "/v1/chat/completions" in api_url:
        root = api_url.split("/v1/chat/completions", 1)[0]
    else:
        root = api_url.rsplit("/", 1)[0]

    logging.info("checking ollama endpoint: %s", root)
    version = requests.get(f"{root}/api/version", timeout=10)
    version.raise_for_status()
    logging.info("ollama version: %s", version.json())

    tags = requests.get(f"{root}/api/tags", timeout=10)
    tags.raise_for_status()
    data = tags.json()
    models = [str(model.get("name", "")) for model in data.get("models", []) if model.get("name")]
    logging.info("available models: %s", models)

    logging.info("checking GLM-OCR SDK import")
    from docling_glm_ocr import GlmOcrRemoteOptions

    opts = GlmOcrRemoteOptions(
        api_url=config.ocr_api_url,
        model_name=config.ocr_model_name,
        timeout=float(config.ocr_timeout_seconds),
        scale=config.ocr_scale,
        max_concurrent_requests=config.ocr_max_concurrent_requests,
    )
    logging.info("sdk options created: %s", opts)

    if config.ocr_model_name not in models:
        logging.error("model not loaded: %s", config.ocr_model_name)
        return 2

    logging.info("preflight passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

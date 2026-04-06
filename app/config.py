from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(slots=True)
class ProviderConfig:
    provider_type: str = "local"
    base_url: str = "http://localhost:8000/v1"
    api_key: str = ""
    model_name: str = "gpt-4.1-mini"
    temperature: float = 0.2
    max_tokens: int = 1800
    timeout_seconds: int = 120


@dataclass(slots=True)
class AppConfig:
    root_path: Path
    vault_path: Path
    incoming_path: Path
    processing_path: Path
    processed_path: Path
    failed_path: Path
    logs_path: Path
    sqlite_db_path: Path
    provider: ProviderConfig
    extraction_backend: str = "pypdf"
    ocr_model_name: str = "glm-ocr:latest"
    ocr_api_url: str = "http://localhost:11434/v1/chat/completions"
    ocr_timeout_seconds: int = 600
    ocr_scale: float = 1.75
    ocr_max_concurrent_requests: int = 1
    ocr_page_batch_size: int = 8
    watcher_poll_interval: float = 2.0
    file_stable_seconds: float = 4.0
    default_output_folder: str = "00 Inbox"
    bases_output_folder: str = "08 Bases"
    log_level: str = "INFO"

    @classmethod
    def from_file(cls, path: Path) -> "AppConfig":
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        root_path = path.parent.resolve()

        def resolve(value: str) -> Path:
            candidate = Path(value)
            return candidate if candidate.is_absolute() else (root_path / candidate).resolve()

        provider = ProviderConfig(
            provider_type=str(data.get("provider_type", "local")),
            base_url=str(data.get("base_url", "http://localhost:8000/v1")),
            api_key=str(data.get("api_key", "")),
            model_name=str(data.get("model_name", "gpt-4.1-mini")),
            temperature=float(data.get("temperature", 0.2)),
            max_tokens=int(data.get("max_tokens", 1800)),
            timeout_seconds=int(data.get("timeout_seconds", 120)),
        )

        return cls(
            root_path=root_path,
            vault_path=resolve(str(data.get("vault_path", "vault"))),
            incoming_path=resolve(str(data.get("incoming_path", "incoming"))),
            processing_path=resolve(str(data.get("processing_path", "processing"))),
            processed_path=resolve(str(data.get("processed_path", "processed"))),
            failed_path=resolve(str(data.get("failed_path", "failed"))),
            logs_path=resolve(str(data.get("logs_path", "logs"))),
            sqlite_db_path=resolve(str(data.get("sqlite_db_path", "data/index.sqlite3"))),
            provider=provider,
            extraction_backend=str(data.get("extraction_backend", "pypdf")),
            ocr_model_name=str(data.get("ocr_model_name", "glm-ocr:latest")),
            ocr_api_url=str(
                data.get(
                    "ocr_api_url",
                    data.get("ocr_base_url", "http://localhost:11434/v1/chat/completions"),
                )
            ),
            ocr_timeout_seconds=int(data.get("ocr_timeout_seconds", 600)),
            ocr_scale=float(data.get("ocr_scale", 1.75)),
            ocr_max_concurrent_requests=int(data.get("ocr_max_concurrent_requests", 1)),
            ocr_page_batch_size=int(data.get("ocr_page_batch_size", 8)),
            watcher_poll_interval=float(data.get("watcher_poll_interval", 2.0)),
            file_stable_seconds=float(data.get("file_stable_seconds", 4.0)),
            default_output_folder=str(data.get("default_output_folder", "00 Inbox")),
            bases_output_folder=str(data.get("bases_output_folder", "08 Bases")),
            log_level=str(data.get("log_level", "INFO")),
        )

    def ensure_directories(self) -> None:
        for path in [
            self.vault_path,
            self.incoming_path,
            self.processing_path,
            self.processed_path,
            self.failed_path,
            self.logs_path,
            self.sqlite_db_path.parent,
            self.vault_path / self.default_output_folder,
            self.vault_path / "01 Paper Notes",
            self.vault_path / "02 Topic Syntheses",
            self.vault_path / "03 Methods",
            self.vault_path / "04 Datasets",
            self.vault_path / "05 Authors",
            self.vault_path / "06 My Projects",
            self.vault_path / "07 Open Questions",
            self.vault_path / self.bases_output_folder,
            self.vault_path / "99 Templates",
        ]:
            path.mkdir(parents=True, exist_ok=True)


def load_config(config_path: str | Path) -> AppConfig:
    return AppConfig.from_file(Path(config_path))


def sample_config() -> dict[str, Any]:
    return {
        "vault_path": "vault",
        "incoming_path": "incoming",
        "processing_path": "processing",
        "processed_path": "processed",
        "failed_path": "failed",
        "logs_path": "logs",
        "sqlite_db_path": "data/index.sqlite3",
        "provider_type": "local",
        "base_url": "http://localhost:8000/v1",
        "api_key": "",
        "model_name": "gpt-4.1-mini",
        "temperature": 0.2,
        "max_tokens": 1800,
        "timeout_seconds": 120,
        "extraction_backend": "pypdf",
        "ocr_model_name": "glm-ocr:latest",
        "ocr_api_url": "http://localhost:11434/v1/chat/completions",
        "ocr_timeout_seconds": 600,
        "ocr_scale": 1.75,
        "ocr_max_concurrent_requests": 1,
        "ocr_page_batch_size": 8,
        "watcher_poll_interval": 2.0,
        "file_stable_seconds": 4.0,
        "default_output_folder": "00 Inbox",
        "bases_output_folder": "08 Bases",
        "log_level": "INFO",
    }

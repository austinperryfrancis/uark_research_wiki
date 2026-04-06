from __future__ import annotations

import logging
from pathlib import Path


def configure_logging(logs_path: Path, level: str = "INFO") -> None:
    logs_path.mkdir(parents=True, exist_ok=True)
    logfile = logs_path / "paper_wiki.log"

    root = logging.getLogger()
    root.setLevel(level.upper())
    root.handlers.clear()

    formatter = logging.Formatter(
        fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    root.addHandler(console)

    file_handler = logging.FileHandler(logfile, encoding="utf-8")
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)

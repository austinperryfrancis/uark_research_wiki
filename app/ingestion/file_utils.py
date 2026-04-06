from __future__ import annotations

import shutil
import time
from pathlib import Path


def is_pdf(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() == ".pdf"


def wait_for_stable_file(path: Path, stable_seconds: float, poll_interval: float = 1.0) -> None:
    last_size = -1
    last_mtime = -1.0
    stable_for = 0.0

    while stable_for < stable_seconds:
        current_size = path.stat().st_size
        current_mtime = path.stat().st_mtime
        if current_size == last_size and current_mtime == last_mtime:
            stable_for += poll_interval
        else:
            stable_for = 0.0
            last_size = current_size
            last_mtime = current_mtime
        time.sleep(poll_interval)


def move_file(src: Path, dest_dir: Path, dest_name: str | None = None) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / (dest_name or src.name)
    shutil.move(str(src), str(target))
    return target


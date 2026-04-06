from __future__ import annotations

import logging
import queue
import threading
import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from app.config import AppConfig
from app.indexing.index_store import IndexStore
from app.ingestion.file_utils import is_pdf, wait_for_stable_file
from app.ingestion.pipeline import ingest_pdf
from app.notes.templates import PromptStore


logger = logging.getLogger(__name__)


class InboxHandler(FileSystemEventHandler):
    def __init__(self, pending: queue.Queue[Path]) -> None:
        self.pending = pending

    def on_created(self, event):  # type: ignore[override]
        if not event.is_directory:
            logger.info("watcher created event: %s", event.src_path)
            self.pending.put(Path(event.src_path))

    def on_moved(self, event):  # type: ignore[override]
        if not event.is_directory:
            logger.info("watcher moved event: %s -> %s", event.src_path, event.dest_path)
            self.pending.put(Path(event.dest_path))


class InboxWatcher:
    def __init__(self, config: AppConfig, index: IndexStore, prompt_store: PromptStore) -> None:
        self.config = config
        self.index = index
        self.prompt_store = prompt_store
        self.pending: queue.Queue[Path] = queue.Queue()
        self.observer = Observer()
        self.stop_event = threading.Event()
        self._debounce: dict[str, float] = {}

    def start(self) -> None:
        handler = InboxHandler(self.pending)
        self.observer.schedule(handler, str(self.config.incoming_path), recursive=False)
        self.observer.start()
        logger.info("watching %s", self.config.incoming_path)
        try:
            while not self.stop_event.is_set():
                self._drain_pending()
                time.sleep(self.config.watcher_poll_interval)
        finally:
            self.observer.stop()
            self.observer.join()

    def stop(self) -> None:
        self.stop_event.set()

    def _drain_pending(self) -> None:
        seen: set[str] = set()
        while True:
            try:
                path = self.pending.get_nowait()
            except queue.Empty:
                return
            key = str(path.resolve()) if path.exists() else str(path)
            if key in seen:
                continue
            seen.add(key)
            now = time.time()
            if now - self._debounce.get(key, 0.0) < max(self.config.file_stable_seconds, 2.0):
                continue
            self._debounce[key] = now
            if not is_pdf(path) or not path.exists():
                continue
            try:
                wait_for_stable_file(path, self.config.file_stable_seconds, self.config.watcher_poll_interval)
                logger.info("watcher ingesting %s", path.name)
                ingest_pdf(path, config=self.config, index=self.index, prompt_store=self.prompt_store)
            except Exception as exc:  # noqa: BLE001
                logger.exception("watcher failed for %s", path)
                self.index.log_event("watcher_error", str(exc))

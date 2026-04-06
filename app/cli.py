from __future__ import annotations

import argparse
import logging
from pathlib import Path

from app.config import load_config
from app.indexing.index_store import IndexStore
from app.ingestion.pipeline import ingest_folder, ingest_pdf, rebuild_index
from app.ingestion.watcher import InboxWatcher
from app.logging_setup import configure_logging
from app.notes.bases_generator import refresh_bases
from app.notes.navigation import refresh_navigation
from app.notes.templates import PromptStore
from app.notes.wiki_maintenance import lint_wiki
from app.providers import build_provider
from app.querying.wiki_query import answer_query
from app.synthesis.author_extractor import extract_authors
from app.synthesis.dataset_extractor import extract_datasets
from app.synthesis.method_extractor import extract_methods
from app.synthesis.topic_synthesizer import summarize_topic


logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="paper-wiki")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--dry-run", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest_one = sub.add_parser("ingest-paper")
    ingest_one.add_argument("pdf_path")
    ingest_one.add_argument("--force", action="store_true", help="reprocess an existing paper hash instead of skipping duplicates")

    ingest_many = sub.add_parser("ingest-folder")
    ingest_many.add_argument("folder_path")
    ingest_many.add_argument("--force", action="store_true", help="reprocess existing paper hashes instead of skipping duplicates")

    sub.add_parser("watch-inbox")
    sub.add_parser("rebuild-index")

    topic = sub.add_parser("summarize-topic")
    topic.add_argument("topic")

    query = sub.add_parser("query-wiki")
    query.add_argument("question")

    sub.add_parser("extract-methods")
    sub.add_parser("extract-datasets")
    sub.add_parser("extract-authors")
    sub.add_parser("refresh-navigation")
    sub.add_parser("lint-wiki")
    sub.add_parser("retry-failed")

    promote = sub.add_parser("promote-note")
    promote.add_argument("note_name")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    config = load_config(args.config)
    config.ensure_directories()
    configure_logging(config.logs_path, config.log_level)
    index = IndexStore(config.sqlite_db_path)
    prompt_store = PromptStore(config.root_path / "prompts")

    if args.command == "ingest-paper":
        ingest_pdf(
            Path(args.pdf_path),
            config=config,
            index=index,
            prompt_store=prompt_store,
            dry_run=args.dry_run,
            force_reprocess=args.force,
        )
    elif args.command == "ingest-folder":
        ingest_folder(
            Path(args.folder_path),
            config=config,
            index=index,
            prompt_store=prompt_store,
            dry_run=args.dry_run,
            force_reprocess=args.force,
        )
    elif args.command == "watch-inbox":
        InboxWatcher(config, index, prompt_store).start()
    elif args.command == "rebuild-index":
        rebuild_index(config, index)
    elif args.command == "summarize-topic":
        summarize_topic(config.vault_path, index, args.topic, build_provider(config.provider), prompt_store)
    elif args.command == "query-wiki":
        result = answer_query(
            config.vault_path,
            index,
            build_provider(config.provider),
            prompt_store.read("query_prompt.txt"),
            args.question,
        )
        print(result.answer_path)
    elif args.command == "extract-methods":
        extract_methods(config.vault_path, index, build_provider(config.provider), prompt_store)
    elif args.command == "extract-datasets":
        extract_datasets(config.vault_path, index, build_provider(config.provider), prompt_store)
    elif args.command == "extract-authors":
        extract_authors(config.vault_path, index, build_provider(config.provider), prompt_store)
    elif args.command == "refresh-navigation":
        refresh_navigation(config.vault_path, index, config.bases_output_folder)
        refresh_bases(config.vault_path, index, config.bases_output_folder)
    elif args.command == "lint-wiki":
        report = lint_wiki(config.vault_path, index)
        print("Missing entity notes:", report.missing_entity_notes)
        print("Orphan candidates:", report.orphan_candidate_notes)
        print("Stale candidates:", report.stale_candidate_notes)
    elif args.command == "retry-failed":
        for pdf in sorted(config.failed_path.glob("*.pdf")):
            ingest_pdf(pdf, config=config, index=index, prompt_store=prompt_store, dry_run=args.dry_run)
    elif args.command == "promote-note":
        source = config.vault_path / config.default_output_folder / args.note_name
        target = config.vault_path / "01 Paper Notes" / args.note_name
        if source.exists():
            target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

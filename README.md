# Paper Wiki

Local-first academic literature wiki for finance research papers, designed for Obsidian.

## What it does

This project ingests PDFs through a watched inbox or the CLI, converts them to Markdown with OCR when enabled, runs a staged analysis pipeline, and writes deterministic literature notes into an Obsidian vault. It also maintains a local SQLite index and generates hub notes plus Obsidian Bases files.

## Architecture

- `app/ingestion/` handles PDF extraction, stable-file detection, the pipeline, and the watcher.
- `app/providers/` wraps OpenAI-compatible chat endpoints for either a local server or OpenRouter.
- `app/indexing/` stores hashes, statuses, and note locations in SQLite.
- `app/notes/` renders Markdown notes, entity stubs, hub notes, and Bases files.
- `prompts/` contains editable staged prompts.

The vault is the frontend. Notes are plain Markdown with conservative internal links, useful properties, and a stable section order.

## Setup

1. Create a Python 3.12+ environment.
2. Install the package:

```bash
pip install -e .
```

3. Copy `config.example.yaml` to `config.yaml` and edit paths plus provider settings.
4. Point `vault_path` at your Obsidian vault folder.
5. If you want OCR-backed PDF conversion, run Ollama locally with `glm-ocr:latest` or `deepseek-ocr` available.

## Local vs OpenRouter

Set `provider_type` in `config.yaml`:

- `local`: use a local OpenAI-compatible endpoint.
- `openrouter`: use OpenRouter with the same request format.

Set `base_url`, `api_key`, `model_name`, `temperature`, `max_tokens`, and `timeout_seconds` in the same file. The rest of the pipeline does not change.

## Watcher

`watch-inbox` monitors `incoming/` with `watchdog`, waits for a file to become stable, hashes the PDF, then runs the ingestion pipeline. Files move through `processing/`, then to `processed/` or `failed/`.

## PDF to Markdown

When `extraction_backend: glm_ocr`, the pipeline uses the `docling-glm-ocr` SDK. Docling handles page rendering and OCR orchestration, while GLM-OCR is called through an OpenAI-compatible `chat/completions` endpoint such as Ollama's `http://localhost:11434/v1/chat/completions`. The extracted Markdown is then used for metadata extraction and final paper analysis.

When `extraction_backend: deepseek_ocr`, the same Docling OCR path is used but the configured `ocr_model_name` should point at your DeepSeek OCR model on Ollama.

## Obsidian output

Paper notes default to `vault/00 Inbox/` for review-first workflow. The note schema uses predictable lowercase snake_case properties and a fixed body section order so Obsidian Properties and Bases stay useful.

Navigation assets are written into the vault as:

- `Literature Home.md`
- `Topics Index.md`
- `Methods Index.md`
- `Datasets Index.md`
- `Recently Added.md`

Base files are written into `vault/08 Bases/` and can be opened directly in Obsidian or embedded in hub notes.

## Prompts

Edit the prompt files in `prompts/` to improve extraction quality:

- `metadata_prompt.txt`
- `chunk_summary_prompt.txt`
- `paper_analysis_prompt.txt`
- `render_note_prompt.txt`
- `topic_synthesis_prompt.txt`
- `method_synthesis_prompt.txt`
- `dataset_synthesis_prompt.txt`
- `author_synthesis_prompt.txt`

## CLI

```bash
paper-wiki ingest-paper path/to/paper.pdf
paper-wiki ingest-folder path/to/folder
paper-wiki watch-inbox
paper-wiki rebuild-index
paper-wiki summarize-topic "Supply Chain Finance"
paper-wiki extract-methods
paper-wiki extract-datasets
paper-wiki extract-authors
paper-wiki refresh-navigation
paper-wiki retry-failed
paper-wiki promote-note "2021 - Example Paper.md"
```

Use `--dry-run` on ingestion commands to exercise the pipeline without writing notes or moving files.

For a single-file smoke test, you can also run:

```powershell
python test_scripts/00_ocr_preflight.py
python run_test.py --pdf "C:\Users\apf006\Documents\Paper Wiki\incoming\your-paper.pdf"
```

## Known limitations

- GLM-OCR and DeepSeek OCR depend on Ollama and a compatible `chat/completions` endpoint being available locally.
- Metadata and analysis quality still depends on the configured model and prompt quality.
- The Bases files are generated from a stable subset of Obsidian's syntax to keep them maintainable.

## Extension points

The code is structured so you can add:

- Zotero ingestion
- better PDF-to-Markdown extraction
- embeddings and semantic search
- Canvas exports
- more advanced maintenance scripts

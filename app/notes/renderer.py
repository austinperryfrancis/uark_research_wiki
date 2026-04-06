from __future__ import annotations

from collections.abc import Iterable

import yaml

from app.models import AnalysisResult, PaperMetadata
from app.utils.time_utils import iso_now


def _yaml_frontmatter(metadata: PaperMetadata) -> str:
    data = metadata.to_frontmatter()
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True).strip()


def _section(title: str, body: str) -> str:
    return f"## {title}\n\n{body.strip() or 'unknown'}\n"


def render_paper_note(
    metadata: PaperMetadata,
    analysis: AnalysisResult,
    note_name: str,
    related_links: Iterable[str] = (),
) -> str:
    related = list(dict.fromkeys([*analysis.related_notes, *related_links]))
    related_text = "\n".join(f"- [[{item}]]" for item in related[:8]) or "- unknown"
    body = "\n".join(
        [
            f"# {metadata.title}",
            "",
            _section("One Paragraph Summary", analysis.one_paragraph_summary),
            _section("Research Question", analysis.research_question),
            _section("Motivation and Literature Context", analysis.motivation_and_literature_context),
            _section("Data and Sample", analysis.data_and_sample),
            _section("Identification Strategy", analysis.identification_strategy),
            _section("Main Findings", analysis.main_findings),
            _section("Contribution", analysis.contribution),
            _section("Best Critiques", analysis.best_critiques),
            _section("Author’s Likely Defense", analysis.author_likely_defense),
            _section("Relevance to My Research", analysis.relevance_to_my_research),
            _section("Memorable Details", analysis.memorable_details),
            _section("Related Notes", related_text),
        ]
    )
    metadata.last_updated = iso_now()
    return f"---\n{_yaml_frontmatter(metadata)}\n---\n\n{body}\n"


def render_entity_note(title: str, body_lines: list[str], frontmatter: dict[str, object] | None = None) -> str:
    fm = yaml.safe_dump(frontmatter or {"title": title, "date_updated": iso_now()}, sort_keys=False, allow_unicode=True).strip()
    body = "\n".join(body_lines).strip() or "unknown"
    return f"---\n{fm}\n---\n\n# {title}\n\n{body}\n"

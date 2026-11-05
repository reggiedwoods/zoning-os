"""Loads the Municode CSV export of the Boston Zoning Code (NR-6)."""

import csv
import io
import re
from dataclasses import dataclass

from app.rag.chunker import PageText, normalize

REQUIRED_COLUMNS = ("Url", "NodeId", "Title", "Subtitle", "Content")
TRUNCATED = "Content is too large for cell."
_PLACEHOLDER = re.compile(r"^_*$")
_SECTION_TITLE = re.compile(r"(?i)^section\s+([0-9A-Z]+(?:-[0-9A-Z]+)*)\.?$")
_ARTICLE_NODE = re.compile(r"^ART(\d+[A-Z]?)")
_FIELD_LIMIT = 10_000_000


class CsvExportError(ValueError):
    pass


@dataclass(frozen=True)
class CsvExport:
    pages: list[PageText]
    skipped_nodes: list[str]


def _section_id(node_id: str, title: str) -> str | None:
    section = _SECTION_TITLE.match(title.strip())
    if section:
        number = section.group(1)
        if node_id.startswith("ENABLING"):
            return f"EA-{number}"
        return number
    article = _ARTICLE_NODE.match(node_id)
    if article and title.strip().upper().startswith("ARTICLE"):
        return f"Art. {article.group(1)}"
    return None


def _label(row: dict[str, str]) -> str:
    title = normalize(row["Title"])
    subtitle = normalize(row["Subtitle"])
    return f"{title} {subtitle}".strip() if subtitle else title


def load_csv_export(data: bytes) -> CsvExport:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CsvExportError("the export isn't UTF-8") from exc
    csv.field_size_limit(_FIELD_LIMIT)
    reader = csv.DictReader(io.StringIO(text, newline=""))
    missing = [
        name for name in REQUIRED_COLUMNS if name not in (reader.fieldnames or ())
    ]
    if missing:
        raise CsvExportError(f"missing columns: {', '.join(missing)}")
    pages: list[PageText] = []
    skipped: list[str] = []
    for row in reader:
        content = normalize(row["Content"])
        if not content or _PLACEHOLDER.match(content) or content == TRUNCATED:
            skipped.append(row["NodeId"])
            continue
        pages.append(
            PageText(
                page_number=len(pages) + 1,
                text=content,
                label=_label(row),
                source_url=row["Url"] or None,
                section_id=_section_id(row["NodeId"], row["Title"]),
            )
        )
    return CsvExport(pages, skipped)

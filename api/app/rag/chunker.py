"""Split extracted pages into passages at section headings."""

import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from app.corpora import CorpusId

TARGET_WORDS = 260  # About 350 tokens.
OVERLAP_WORDS = 38  # About 50 tokens.
HEADER_SHARE = 0.3
_EDGE_LINES = 2
_DIGITS = re.compile(r"\d+")
_SPACE = re.compile(r"\s+")

_ICC_SECTION = r"^SECTION (?P<id>R?\d{3,4})\s+(?P<title>[A-Z][A-Z ,'&/()-]{2,})$"
HEADING_PATTERNS: dict[CorpusId, tuple[re.Pattern[str], ...]] = {
    CorpusId.IBC_2021: (
        re.compile(_ICC_SECTION),
        re.compile(
            r"^(?P<id>[A-Q]{0,2}\d{3,4}(?:\.\d+)+)\s+(?P<title>[A-Z][^.]{1,80})\.(?:\s|$)"
        ),
    ),
    CorpusId.IRC_2021: (
        re.compile(_ICC_SECTION),
        re.compile(
            r"^(?P<id>(?:[RNMPGE]|A[A-Z]{1,2})\d{3,4}(?:\.\d+)*)\s+"
            r"(?P<title>[A-Z][^.]{1,80})\.(?:\s|$)"
        ),
    ),
    CorpusId.MA_225CMR22: (
        re.compile(r"^(?P<id>R\d{3}(?:\.\d+)*)\s+(?P<title>[A-Z][^.]{1,80})\.(?:\s|$)"),
        re.compile(r"^(?P<id>22\.\d{2})(?:\s*:)?\s+(?P<title>[A-Z][^.]{1,80})"),
    ),
    CorpusId.BOSTON_ZONING: (),
}
# Appendix sections such as AQ104.1 keep their letters.
SECTION_TOKEN = re.compile(
    r"\b((?:A[A-Z]{1,2}|[A-Q]|[RNMPGE])?\d{3,4}(?:\.\d+)+|R\d{3}|\d{1,3}[A-Z]?-\d{1,3}[A-Z]?)\b"
)


@dataclass(frozen=True)
class PageText:
    page_number: int
    text: str
    label: str | None = None
    source_url: str | None = None
    section_id: str | None = None


@dataclass(frozen=True)
class Chunk:
    ordinal: int
    section_id: str | None
    heading: str
    page_start: int
    page_end: int
    text: str


@dataclass
class _Section:
    section_id: str | None
    heading: str
    words: list[tuple[str, int]]


def normalize(text: str) -> str:
    return _SPACE.sub(" ", text).strip()


def _edge_key(line: str) -> str:
    return _DIGITS.sub("#", normalize(line))


def _edges(lines: Sequence[str]) -> list[str]:
    kept = [line for line in lines if line.strip()]
    return kept[:_EDGE_LINES] + kept[-_EDGE_LINES:]


def repeated_edge_lines(pages: Sequence[PageText]) -> set[str]:
    """Running headers and footers: edge lines that recur on many pages."""
    if len(pages) < 3:
        return set()
    counts = Counter(
        key
        for page in pages
        for key in {_edge_key(line) for line in _edges(page.text.splitlines())}
    )
    threshold = HEADER_SHARE * len(pages)
    return {key for key, count in counts.items() if count >= threshold and key}


def _match_heading(line: str, corpus: CorpusId) -> tuple[str, str] | None:
    for pattern in HEADING_PATTERNS[corpus]:
        match = pattern.match(line)
        if match:
            return match["id"], normalize(match["title"]).rstrip(".")
    return None


def _sections(pages: Sequence[PageText], corpus: CorpusId) -> list[_Section]:
    repeated = repeated_edge_lines(pages)
    sections: list[_Section] = []
    current = _Section(None, "", [])
    for page in pages:
        if page.label is not None:  # Pre-split sources: one section per page.
            sections.append(current)
            current = _Section(page.section_id, page.label, [])
        for line in page.text.splitlines():
            stripped = line.strip()
            if not stripped or _edge_key(stripped) in repeated:
                continue
            heading = _match_heading(stripped, corpus)
            if heading:
                sections.append(current)
                current = _Section(heading[0], heading[1], [])
            current.words.extend((word, page.page_number) for word in stripped.split())
    sections.append(current)
    return [section for section in sections if section.words]


def _windows(count: int) -> list[tuple[int, int]]:
    if count <= TARGET_WORDS:
        return [(0, count)]
    step = TARGET_WORDS - OVERLAP_WORDS
    windows = []
    start = 0
    while start < count:
        end = min(start + TARGET_WORDS, count)
        windows.append((start, end))
        if end == count:
            break
        start += step
    return windows


def chunk_pages(pages: Sequence[PageText], corpus: CorpusId) -> list[Chunk]:
    chunks: list[Chunk] = []
    for section in _sections(pages, corpus):
        for start, end in _windows(len(section.words)):
            words = section.words[start:end]
            chunks.append(
                Chunk(
                    ordinal=len(chunks),
                    section_id=section.section_id,
                    heading=section.heading or "Front matter",
                    page_start=words[0][1],
                    page_end=words[-1][1],
                    text=" ".join(word for word, _page in words),
                )
            )
    return chunks


def section_token(query: str) -> str | None:
    """A section number in the question, such as R305.1, 1004.5 or 39-16."""
    match = SECTION_TOKEN.search(query.upper())
    return match.group(1) if match else None

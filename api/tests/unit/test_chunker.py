import time

import pytest

from app.corpora import CorpusId
from app.rag.chunker import (
    HEADING_PATTERNS,
    OVERLAP_WORDS,
    TARGET_WORDS,
    PageText,
    chunk_pages,
    repeated_edge_lines,
    section_token,
)

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("corpus", "line", "section_id", "heading"),
    [
        (
            CorpusId.IRC_2021,
            "R305.1 Minimum height. Ceilings are 7 feet.",
            "R305.1",
            "Minimum height",
        ),
        (CorpusId.IRC_2021, "SECTION R305 CEILING HEIGHT", "R305", "CEILING HEIGHT"),
        (
            CorpusId.IBC_2021,
            "1004.5 Areas without fixed seating. Text.",
            "1004.5",
            "Areas without fixed seating",
        ),
        (CorpusId.IBC_2021, "SECTION 1004 OCCUPANT LOAD", "1004", "OCCUPANT LOAD"),
        (
            CorpusId.MA_225CMR22,
            "R402.1 General requirements. Text.",
            "R402.1",
            "General requirements",
        ),
        (
            CorpusId.MA_225CMR22,
            "22.01: Purpose and Scope",
            "22.01",
            "Purpose and Scope",
        ),
        (CorpusId.MA_225CMR22, "22.02 Definitions", "22.02", "Definitions"),
    ],
)
def test_chunker_splits_on_section_headings(
    corpus: CorpusId, line: str, section_id: str, heading: str
) -> None:
    chunks = chunk_pages([PageText(1, f"Intro text.\n{line}\nMore text.")], corpus)
    assert [chunk.section_id for chunk in chunks] == [None, section_id]
    assert chunks[1].heading == heading
    assert chunks[0].heading == "Front matter"


def test_cmr_heading_pattern_is_linear_on_long_whitespace() -> None:
    # Overlapping \s* and \s+ once made a failed match quadratic in the spaces.
    line = "22.01" + " " * 50_000 + "x"
    started = time.perf_counter()
    assert not any(p.match(line) for p in HEADING_PATTERNS[CorpusId.MA_225CMR22])
    assert time.perf_counter() - started < 0.1


def test_running_headers_removed() -> None:
    bodies = [
        "Stairs need rails.",
        "Doors swing out.",
        "Roofs drain water.",
        "Walls resist fire.",
    ]
    pages = [
        PageText(n, f"SAMPLE CODE\nR30{n}.1 Rule. {body}\nPage {n}")
        for n, body in enumerate(bodies, start=1)
    ]
    assert repeated_edge_lines(pages) == {"SAMPLE CODE", "Page #"}
    chunks = chunk_pages(pages, CorpusId.IRC_2021)
    assert all(
        "SAMPLE CODE" not in chunk.text and "Page" not in chunk.text for chunk in chunks
    )


def test_few_pages_keep_their_edges() -> None:
    assert repeated_edge_lines([PageText(1, "A"), PageText(2, "A")]) == set()


def test_long_section_splits_with_overlap_and_tracks_pages() -> None:
    words = [f"w{i}" for i in range(TARGET_WORDS + 100)]
    pages = [
        PageText(1, "R301.1 Long. " + " ".join(words[:200])),
        PageText(2, " ".join(words[200:])),
    ]
    chunks = chunk_pages(pages, CorpusId.IRC_2021)
    assert len(chunks) == 2
    assert chunks[0].page_start == 1
    assert chunks[1].page_end == 2
    first, second = chunks[0].text.split(), chunks[1].text.split()
    assert first[-OVERLAP_WORDS:] == second[:OVERLAP_WORDS]
    assert [chunk.ordinal for chunk in chunks] == [0, 1]


def test_labelled_pages_are_one_section_each() -> None:
    pages = [
        PageText(1, "First body.", label="Section 1-1. One.", section_id="1-1"),
        PageText(2, "Second body.", label="Section 1-2. Two.", section_id="1-2"),
    ]
    chunks = chunk_pages(pages, CorpusId.BOSTON_ZONING)
    assert [(c.section_id, c.heading, c.page_start) for c in chunks] == [
        ("1-1", "Section 1-1. One.", 1),
        ("1-2", "Section 1-2. Two.", 2),
    ]


@pytest.mark.parametrize(
    ("query", "token"),
    [
        ("What does r305.1 say?", "R305.1"),
        ("Table 1004.5 please", "1004.5"),
        ("Explain section 39-16", "39-16"),
        ("Section 6-3A appeals", "6-3A"),
        ("Appendix AQ104.1.1 ceilings", "AQ104.1.1"),
        ("ceiling height in 2021", None),
    ],
)
def test_section_token(query: str, token: str | None) -> None:
    assert section_token(query) == token

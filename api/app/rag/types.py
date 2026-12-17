from dataclasses import dataclass
from typing import Literal
from uuid import UUID


@dataclass(frozen=True)
class RetrievedPassage:
    id: UUID
    corpus: str
    document_id: UUID
    document_title: str
    section_id: str | None
    heading: str
    page_start: int
    page_end: int
    text: str
    source_url: str | None
    score: float


@dataclass(frozen=True)
class Retrieval:
    passages: list[RetrievedPassage]
    # Lexical or strong semantic support. RRF ranks alone can't show it, because the
    # vector list always has a first place, however off-topic the question.
    has_evidence: bool


@dataclass(frozen=True)
class GeneratedCitation:
    passage_index: int
    quote: str


@dataclass(frozen=True)
class Segment:
    text: str
    citations: tuple[GeneratedCitation, ...] = ()


@dataclass(frozen=True)
class Generation:
    status: Literal["answered", "refused"]
    segments: tuple[Segment, ...] = ()

"""BR-1 and BR-3: keep only citations that point into the retrieved passages."""

from collections.abc import Sequence
from dataclasses import dataclass

from app.rag.chunker import normalize
from app.rag.types import GeneratedCitation, RetrievedPassage, Segment


@dataclass(frozen=True)
class ValidCitation:
    number: int
    passage: RetrievedPassage
    quote: str


@dataclass(frozen=True)
class ValidatedAnswer:
    text: str
    citations: list[ValidCitation]


def _is_valid(
    citation: GeneratedCitation, passages: Sequence[RetrievedPassage]
) -> bool:
    if not 0 <= citation.passage_index < len(passages):
        return False
    quote = normalize(citation.quote)
    return bool(quote) and quote in passages[citation.passage_index].text


def validate_citations(
    segments: Sequence[Segment], passages: Sequence[RetrievedPassage]
) -> ValidatedAnswer:
    """Number the valid citations and mark them in the text as [n].

    Text with no valid citation is kept only alongside cited text, so an answer can
    never consist of uncited claims alone.
    """
    numbers: dict[tuple[int, str], int] = {}
    citations: list[ValidCitation] = []
    parts: list[str] = []
    for segment in segments:
        markers = []
        for citation in segment.citations:
            if not _is_valid(citation, passages):
                continue
            key = (citation.passage_index, normalize(citation.quote))
            if key not in numbers:
                numbers[key] = len(citations) + 1
                citations.append(
                    ValidCitation(
                        numbers[key], passages[citation.passage_index], key[1]
                    )
                )
            markers.append(f"[{numbers[key]}]")
        body = segment.text.rstrip()
        parts.append(body + "".join(markers) + segment.text[len(body) :])
    if not citations:
        return ValidatedAnswer("", [])
    return ValidatedAnswer("".join(parts).strip(), citations)

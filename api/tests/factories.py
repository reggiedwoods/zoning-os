from uuid import UUID, uuid7

from app.rag.types import RetrievedPassage

DANA = UUID("01a1a9dd-629a-7079-93ce-7109f94150b3")
ALEX = UUID("01a1a9dd-629a-7079-93ce-71082deab73c")
LUIS = UUID("01a1a9dd-629a-7079-93ce-710aadc7369b")


def passage(
    text: str = "R305.1 Minimum height. Ceilings shall be at least 7 feet. Bathrooms may be lower.",
    *,
    corpus: str = "irc-2021",
    section_id: str | None = "R305.1",
    page: int = 2,
    source_url: str | None = None,
) -> RetrievedPassage:
    return RetrievedPassage(
        id=uuid7(),
        corpus=corpus,
        document_id=uuid7(),
        document_title="Sample Residential Code",
        section_id=section_id,
        heading="Minimum height",
        page_start=page,
        page_end=page,
        text=text,
        source_url=source_url,
        score=0.03,
    )

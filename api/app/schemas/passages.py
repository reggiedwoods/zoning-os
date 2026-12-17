from uuid import UUID

from app.corpora import CorpusId
from app.schemas.common import ResponseModel


class PassageOut(ResponseModel):
    id: UUID
    corpus: CorpusId
    corpus_label: str
    document_id: UUID
    document_title: str
    section_id: str | None
    heading: str
    page_start: int
    page_end: int
    text: str
    source_url: str | None
    citation_label: str


class PassageHit(PassageOut):
    score: float


class PassageDetail(PassageOut):
    previous_id: UUID | None
    next_id: UUID | None

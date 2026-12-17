from datetime import datetime
from uuid import UUID

from app.corpora import CorpusId
from app.schemas.common import ResponseModel


class DocumentOut(ResponseModel):
    id: UUID
    corpus: CorpusId
    title: str
    edition: str
    sha256: str
    page_count: int
    passage_count: int
    ingested_at: datetime


class PageOut(ResponseModel):
    document_id: UUID
    document_title: str
    corpus: CorpusId
    page_number: int
    page_count: int
    label: str | None
    source_url: str | None
    text: str

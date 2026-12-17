from datetime import datetime
from uuid import UUID

from app.corpora import CorpusId
from app.schemas.common import ResponseModel


class IngestionRunOut(ResponseModel):
    id: UUID
    source_key: str
    corpus: CorpusId | None
    document_title: str | None
    status: str
    empty_pages: list[int]
    skipped_nodes: list[str]
    passage_count: int
    started_at: datetime
    finished_at: datetime | None
    duration_seconds: float | None
    error: str | None


class IngestionRunList(ResponseModel):
    items: list[IngestionRunOut]

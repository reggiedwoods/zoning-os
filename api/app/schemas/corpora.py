from typing import Literal

from app.corpora import CorpusId
from app.schemas.common import ResponseModel


class CorpusOut(ResponseModel):
    id: CorpusId
    label: str
    short_label: str
    edition: str
    status: Literal["ready", "empty"]
    document_count: int
    passage_count: int


class CorpusList(ResponseModel):
    items: list[CorpusOut]

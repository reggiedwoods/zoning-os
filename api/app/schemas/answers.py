from typing import Literal
from uuid import UUID

from pydantic import Field

from app.corpora import CorpusId
from app.schemas.common import RequestModel, ResponseModel
from app.schemas.passages import PassageHit
from app.schemas.search import Corpora, QuestionText


class AnswerRequest(RequestModel):
    question: QuestionText
    corpora: Corpora = Field(default_factory=list, validate_default=True)


class Citation(ResponseModel):
    number: int
    passage_id: UUID
    corpus: CorpusId
    document_id: UUID
    document_title: str
    section_id: str | None
    heading: str
    page_start: int
    page_end: int
    quote: str
    source_url: str | None
    citation_label: str


AnswerStatusName = Literal["answered", "insufficient_evidence", "unavailable"]


class AnswerResponse(ResponseModel):
    question_id: UUID
    answer_status: AnswerStatusName
    answer_text: str | None
    citations: list[Citation]
    passages: list[PassageHit]
    notice: str | None

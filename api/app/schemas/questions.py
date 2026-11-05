from datetime import datetime
from uuid import UUID

from app.corpora import CorpusId
from app.schemas.answers import AnswerStatusName, Citation
from app.schemas.common import ResponseModel


class QuestionOut(ResponseModel):
    id: UUID
    question: str
    corpora: list[CorpusId]
    answer_status: AnswerStatusName
    answer_text: str | None
    citations: list[Citation]
    created_at: datetime

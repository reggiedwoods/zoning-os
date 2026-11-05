from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.corpora import CorpusId
from app.generation.base import Generator
from app.models import AnswerStatus, Question
from app.rag.citations import ValidatedAnswer, validate_citations
from app.rag.types import RetrievedPassage
from app.repositories.questions import QuestionRepository
from app.schemas.answers import AnswerResponse
from app.services.presenters import citation, passage_hit
from app.services.retrieval import RetrievalService

ANSWER_LIMIT = 8
# BR-4: the one home of the notice on every answered response.
ANSWER_NOTICE = (
    "Not legal advice. IBC and IRC text is the 2021 model code. Massachusetts amends "
    "it in 780 CMR, which this tool does not include. Confirm with the building or "
    "zoning official."
)


@dataclass(frozen=True)
class Outcome:
    status: AnswerStatus
    validated: ValidatedAnswer
    passages: list[RetrievedPassage]


class AnswerService:
    def __init__(
        self,
        session: AsyncSession,
        retrieval: RetrievalService,
        generator: Generator,
    ) -> None:
        self._session = session
        self._retrieval = retrieval
        self._generator = generator

    async def answer(
        self, user_id: UUID, question: str, corpora: Sequence[CorpusId]
    ) -> AnswerResponse:
        retrieval = await self._retrieval.search(question, corpora, ANSWER_LIMIT)
        status, validated = await self._generate(
            question, retrieval.passages, has_evidence=retrieval.has_evidence
        )
        return await self._persist(
            user_id, question, corpora, Outcome(status, validated, retrieval.passages)
        )

    async def _generate(
        self,
        question: str,
        passages: list[RetrievedPassage],
        *,
        has_evidence: bool,
    ) -> tuple[AnswerStatus, ValidatedAnswer]:
        empty = ValidatedAnswer("", [])
        if not passages or not has_evidence:  # Weak evidence never reaches the model.
            return AnswerStatus.INSUFFICIENT_EVIDENCE, empty
        generation = await self._generator.generate(question, passages)
        if generation.status == "refused":
            return AnswerStatus.UNAVAILABLE, empty
        validated = validate_citations(generation.segments, passages)
        if not validated.citations:  # BR-1: no valid citation means no answer.
            return AnswerStatus.INSUFFICIENT_EVIDENCE, empty
        return AnswerStatus.ANSWERED, validated

    async def _persist(
        self,
        user_id: UUID,
        question: str,
        corpora: Sequence[CorpusId],
        outcome: Outcome,
    ) -> AnswerResponse:
        status, validated = outcome.status, outcome.validated
        citations = [citation(valid) for valid in validated.citations]
        stored = await QuestionRepository(self._session).add(
            Question(
                user_id=user_id,
                question=question,
                corpora=[str(corpus) for corpus in corpora],
                answer_status=status,
                answer_text=validated.text or None,
                citations=[item.model_dump(mode="json") for item in citations],
            )
        )
        await self._session.commit()
        answered = status is AnswerStatus.ANSWERED
        return AnswerResponse(
            question_id=stored.id,
            answer_status=status,
            answer_text=validated.text if answered else None,
            citations=citations,
            passages=[passage_hit(passage) for passage in outcome.passages],
            notice=ANSWER_NOTICE if answered else None,
        )

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import NotFoundError
from app.repositories.base import PageRequest, parse_id
from app.repositories.questions import QuestionRepository
from app.schemas.common import Page
from app.schemas.questions import QuestionOut
from app.services.presenters import question_out


class QuestionService:
    def __init__(self, session: AsyncSession) -> None:
        self._questions = QuestionRepository(session)

    async def list(self, user_id: UUID, request: PageRequest) -> Page[QuestionOut]:
        rows, total = await self._questions.list_for_user(user_id, request)
        return Page(
            items=[question_out(question) for (question,) in rows],
            page=request.page,
            total=total,
        )

    async def get(self, user_id: UUID, raw_question_id: str) -> QuestionOut:
        question_id = parse_id(raw_question_id)
        question = (
            await self._questions.get_for_user(user_id, question_id)
            if question_id
            else None
        )
        if question is None:  # Someone else's question looks the same as none.
            raise NotFoundError("Question not found")
        return question_out(question)

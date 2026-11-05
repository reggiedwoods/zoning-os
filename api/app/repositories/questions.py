from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Question
from app.repositories.base import PageRequest, paginate


class QuestionRepository:
    """BR-9: every read is scoped to its owner here, not only in the router."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, question: Question) -> Question:
        self._session.add(question)
        await self._session.flush()
        return question

    async def list_for_user(
        self, user_id: UUID, request: PageRequest
    ) -> tuple[list[Any], int]:
        statement = (
            select(Question)
            .where(Question.user_id == user_id)
            .order_by(Question.created_at.desc(), Question.id.desc())
        )
        return await paginate(self._session, statement, request)

    async def get_for_user(self, user_id: UUID, question_id: UUID) -> Question | None:
        return await self._session.scalar(
            select(Question).where(
                Question.id == question_id, Question.user_id == user_id
            )
        )

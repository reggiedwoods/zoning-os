from typing import Annotated

from fastapi import APIRouter, Path

from app.deps import CurrentUserDep, PageDep, QuestionServiceDep
from app.schemas.common import Page
from app.schemas.errors import error_responses
from app.schemas.questions import QuestionOut

router = APIRouter(tags=["history"])


@router.get("/questions", responses=error_responses(401, 422))
async def list_questions(
    user: CurrentUserDep, questions: QuestionServiceDep, page: PageDep
) -> Page[QuestionOut]:
    return await questions.list(user.id, page)


@router.get("/questions/{question_id}", responses=error_responses(401, 404, 422))
async def get_question(
    user: CurrentUserDep,
    questions: QuestionServiceDep,
    question_id: Annotated[str, Path(max_length=64)],
) -> QuestionOut:
    return await questions.get(user.id, question_id)

from fastapi import APIRouter, Request

from app.deps import AnswerServiceDep, CurrentUserDep
from app.rate_limit import enforce_answer_limit
from app.schemas.answers import AnswerRequest, AnswerResponse
from app.schemas.errors import error_responses

router = APIRouter(tags=["ask"])


@router.post(
    "/answers", responses=error_responses(400, 401, 413, 415, 422, 429, 502, 503)
)
async def answer(
    request: Request,
    body: AnswerRequest,
    user: CurrentUserDep,
    answers: AnswerServiceDep,
) -> AnswerResponse:
    await enforce_answer_limit(request=request)
    return await answers.answer(user.id, body.question, body.corpora)

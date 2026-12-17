from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Annotated

from fastapi import Depends, Header, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ForbiddenError, UnauthorizedError
from app.generation.base import Generator
from app.logging_config import user_id_var
from app.models import Role, User
from app.rag.embedder import Embedder
from app.repositories.base import MAX_PAGE, PageRequest, parse_id
from app.repositories.users import UserRepository
from app.services.answers import AnswerService
from app.services.corpora import CatalogService
from app.services.questions import QuestionService
from app.services.retrieval import RetrievalService


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.session_factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def get_current_user(
    session: SessionDep, x_user_id: Annotated[str | None, Header()] = None
) -> User:
    """The one identity seam (simulated login): replace this body to adopt OIDC."""
    user_id = parse_id(x_user_id or "")
    user = await UserRepository(session).get(user_id) if user_id else None
    if user is None:
        raise UnauthorizedError("Missing or unknown user identity")
    user_id_var.set(str(user.id))
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


def _role_dependency(role: Role) -> Callable[[User], Awaitable[User]]:
    async def check(user: CurrentUserDep) -> User:
        if user.role != role:
            raise ForbiddenError("This action needs a different role")
        return user

    return check


AdminDep = Annotated[User, Depends(_role_dependency(Role.ADMIN))]


def get_page_request(
    page: Annotated[int, Query(ge=1, le=MAX_PAGE)] = 1,
) -> PageRequest:
    return PageRequest(page=page)


PageDep = Annotated[PageRequest, Depends(get_page_request)]


def get_embedder(request: Request) -> Embedder:
    embedder: Embedder = request.app.state.embedder
    return embedder


def get_generator(request: Request) -> Generator:
    generator: Generator = request.app.state.generator
    return generator


def get_retrieval_service(
    request: Request,
    session: SessionDep,
    embedder: Annotated[Embedder, Depends(get_embedder)],
) -> RetrievalService:
    return RetrievalService(
        session, embedder, request.app.state.settings.min_vector_similarity
    )


RetrievalDep = Annotated[RetrievalService, Depends(get_retrieval_service)]


def get_answer_service(
    session: SessionDep,
    retrieval: RetrievalDep,
    generator: Annotated[Generator, Depends(get_generator)],
) -> AnswerService:
    return AnswerService(session, retrieval, generator)


def get_catalog_service(session: SessionDep) -> CatalogService:
    return CatalogService(session)


def get_question_service(session: SessionDep) -> QuestionService:
    return QuestionService(session)


AnswerServiceDep = Annotated[AnswerService, Depends(get_answer_service)]
CatalogDep = Annotated[CatalogService, Depends(get_catalog_service)]
QuestionServiceDep = Annotated[QuestionService, Depends(get_question_service)]

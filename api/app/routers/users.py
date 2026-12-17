from fastapi import APIRouter

from app.deps import CurrentUserDep, SessionDep
from app.repositories.users import UserRepository
from app.schemas.errors import error_responses
from app.schemas.users import UserList, UserOut

router = APIRouter(tags=["users"])


@router.get("/users")
async def list_users(session: SessionDep) -> UserList:
    """Seeded identities for the simulated-login switcher."""
    users = await UserRepository(session).list()
    return UserList(items=[UserOut.model_validate(user) for user in users])


@router.get("/me", responses=error_responses(401))
async def me(user: CurrentUserDep) -> UserOut:
    return UserOut.model_validate(user)

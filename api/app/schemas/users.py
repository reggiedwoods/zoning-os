from uuid import UUID

from app.models import Role
from app.schemas.common import ResponseModel


class UserOut(ResponseModel):
    id: UUID
    name: str
    role: Role


class UserList(ResponseModel):
    items: list[UserOut]

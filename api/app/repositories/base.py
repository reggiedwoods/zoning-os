from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

PAGE_SIZE = 20
MAX_PAGE = 10_000


@dataclass(frozen=True)
class PageRequest:
    page: int = 1
    size: int = PAGE_SIZE

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


async def paginate(
    session: AsyncSession, statement: Select[Any], request: PageRequest
) -> tuple[list[Any], int]:
    count = select(func.count()).select_from(statement.order_by(None).subquery())
    total = await session.scalar(count) or 0
    rows = await session.execute(statement.limit(request.size).offset(request.offset))
    return list(rows.all()), total


def parse_id(raw: str) -> UUID | None:
    """Malformed ids are treated as unknown, so they return 404 rather than 422."""
    try:
        return UUID(raw)
    except ValueError:
        return None

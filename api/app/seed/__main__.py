"""Upserts the seeded users: python -m app.seed."""

import asyncio
import json
from pathlib import Path
from uuid import UUID

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import Settings, get_settings
from app.models import User

USERS_FILE = Path(__file__).with_name("users.json")


def seed_rows() -> list[dict[str, object]]:
    raw = json.loads(USERS_FILE.read_text())
    return [
        {"id": UUID(row["id"]), "name": row["name"], "role": row["role"]} for row in raw
    ]


async def seed(settings: Settings) -> None:
    engine = create_async_engine(settings.database_url, hide_parameters=True)
    statement = insert(User).values(seed_rows())
    statement = statement.on_conflict_do_update(
        index_elements=[User.id],
        set_={"name": statement.excluded.name, "role": statement.excluded.role},
    )
    async with engine.begin() as connection:
        await connection.execute(statement)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed(get_settings()))

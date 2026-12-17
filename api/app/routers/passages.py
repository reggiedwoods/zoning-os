from typing import Annotated

from fastapi import APIRouter, Path

from app.deps import CatalogDep, CurrentUserDep
from app.schemas.errors import error_responses
from app.schemas.passages import PassageDetail

router = APIRouter(tags=["library"])


@router.get("/passages/{passage_id}", responses=error_responses(401, 404, 422))
async def get_passage(
    _user: CurrentUserDep,
    catalog: CatalogDep,
    passage_id: Annotated[str, Path(max_length=64)],
) -> PassageDetail:
    return await catalog.passage(passage_id)

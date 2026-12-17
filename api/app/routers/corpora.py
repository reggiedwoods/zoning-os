from fastapi import APIRouter

from app.deps import CatalogDep, CurrentUserDep
from app.schemas.corpora import CorpusList
from app.schemas.errors import error_responses

router = APIRouter(tags=["library"])


@router.get("/corpora", responses=error_responses(401))
async def list_corpora(_user: CurrentUserDep, catalog: CatalogDep) -> CorpusList:
    return CorpusList(items=await catalog.corpora())

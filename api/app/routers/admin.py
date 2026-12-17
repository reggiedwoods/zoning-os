from fastapi import APIRouter

from app.deps import AdminDep, CatalogDep
from app.schemas.admin import IngestionRunList
from app.schemas.errors import error_responses

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/ingestion-runs", responses=error_responses(401, 403))
async def ingestion_runs(_admin: AdminDep, catalog: CatalogDep) -> IngestionRunList:
    return IngestionRunList(items=await catalog.ingestion_runs())

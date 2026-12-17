from typing import Annotated

from fastapi import APIRouter, Path, Query

from app.corpora import CorpusId
from app.deps import CatalogDep, CurrentUserDep, PageDep
from app.schemas.common import Page
from app.schemas.documents import DocumentOut, PageOut
from app.schemas.errors import error_responses

router = APIRouter(tags=["library"])
MAX_PAGE_NUMBER = 100_000


@router.get("/documents", responses=error_responses(401, 422))
async def list_documents(
    _user: CurrentUserDep,
    catalog: CatalogDep,
    page: PageDep,
    corpus: Annotated[CorpusId | None, Query()] = None,
) -> Page[DocumentOut]:
    return await catalog.documents(corpus, page)


@router.get(
    "/documents/{document_id}/pages/{page_number}",
    responses=error_responses(401, 404, 422),
)
async def get_page(
    _user: CurrentUserDep,
    catalog: CatalogDep,
    document_id: Annotated[str, Path(max_length=64)],
    page_number: Annotated[int, Path(ge=0, le=MAX_PAGE_NUMBER)],
) -> PageOut:
    return await catalog.page(document_id, page_number)

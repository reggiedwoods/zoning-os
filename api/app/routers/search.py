from fastapi import APIRouter, Request

from app.deps import CurrentUserDep, RetrievalDep
from app.rate_limit import enforce_search_limit
from app.schemas.errors import error_responses
from app.schemas.search import SearchRequest, SearchResponse
from app.services.presenters import passage_hit

router = APIRouter(tags=["ask"])


@router.post("/search", responses=error_responses(400, 401, 413, 415, 422, 429))
async def search(
    request: Request,
    body: SearchRequest,
    _user: CurrentUserDep,
    retrieval: RetrievalDep,
) -> SearchResponse:
    await enforce_search_limit(request=request)
    result = await retrieval.search(body.query, body.corpora, body.limit)
    return SearchResponse(
        passages=[passage_hit(passage) for passage in result.passages]
    )

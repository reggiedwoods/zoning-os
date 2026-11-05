from typing import Annotated, Any

from pydantic import AfterValidator, BeforeValidator, Field

from app.corpora import CorpusId
from app.schemas.common import (
    MAX_CORPORA,
    RequestModel,
    ResponseModel,
    clean_text,
    unique_corpora,
)
from app.schemas.passages import PassageHit

# Validation counts characters after control characters are removed (BR-6). The
# pattern states that rule in the contract: at least three visible characters.
VISIBLE_TEXT = r"^(?:[\s\S]*[^\s\x00-\x1f\x7f-\x9f]){3}"
QuestionText = Annotated[
    str,
    BeforeValidator(clean_text),
    Field(min_length=3, max_length=1000, json_schema_extra={"pattern": VISIBLE_TEXT}),
]
Corpora = Annotated[
    list[Annotated[CorpusId, Field(strict=False)]],
    Field(max_length=MAX_CORPORA * 4),
    AfterValidator(unique_corpora),
]
DEFAULT_LIMIT = 8


def _integral_float(value: Any) -> Any:
    """JSON Schema counts 12.0 as an integer, so accept it; "12" stays rejected."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


Limit = Annotated[int, Field(ge=1, le=20), BeforeValidator(_integral_float)]


class SearchRequest(RequestModel):
    query: QuestionText
    corpora: Corpora = Field(default_factory=list, validate_default=True)
    limit: Limit = DEFAULT_LIMIT


class SearchResponse(ResponseModel):
    passages: list[PassageHit]

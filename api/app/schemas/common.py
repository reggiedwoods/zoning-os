import re
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.corpora import CorpusId

_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f-\x9f]")
MAX_CORPORA = len(CorpusId)


class RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class ResponseModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


def clean_text(value: Any) -> Any:
    """Strip control characters and outer whitespace before length checks (BR-6)."""
    if isinstance(value, str):
        return _CONTROL_CHARS.sub(" ", value).strip()
    return value


def unique_corpora(values: list[CorpusId]) -> list[CorpusId]:
    """BR-2: an empty list means every corpus, and duplicates collapse."""
    return list(dict.fromkeys(values)) or list(CorpusId)


class Page[T](BaseModel):
    items: list[T]
    page: int
    total: int

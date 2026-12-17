import tomllib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.corpora import CorpusId


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    corpus: CorpusId
    source_key: str = Field(pattern=r"^[a-z0-9-]{3,64}$")
    title: str = Field(min_length=1, max_length=300)
    edition: str = Field(min_length=1, max_length=100)
    file: str = Field(min_length=1, max_length=300)
    format: Literal["pdf", "municode_csv"]
    sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")


class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    sources: list[Source]


def load_manifest(path: Path) -> Manifest:
    with path.open("rb") as handle:
        return Manifest.model_validate(tomllib.load(handle))

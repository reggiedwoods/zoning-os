from collections.abc import Sequence
from typing import Protocol

from app.rag.types import Generation, RetrievedPassage


class Generator(Protocol):
    async def generate(
        self, question: str, passages: Sequence[RetrievedPassage]
    ) -> Generation: ...

    async def aclose(self) -> None: ...

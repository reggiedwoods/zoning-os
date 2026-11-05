import asyncio
import hashlib
import math
import re
from collections.abc import Sequence
from typing import Any, Protocol

from app.config import Settings
from app.models import EMBEDDING_DIM

MODEL_NAME = "BAAI/bge-small-en-v1.5"
BATCH_SIZE = 64
_WORD = re.compile(r"[a-z0-9]+(?:\.[a-z0-9]+)*")


class Embedder(Protocol):
    async def embed_passages(self, texts: Sequence[str]) -> list[list[float]]: ...

    async def embed_query(self, text: str) -> list[float]: ...


class FastEmbedder:
    """bge-small on CPU. Encoding is synchronous, so it runs in a worker thread."""

    def __init__(self, cache_dir: str | None = None) -> None:
        from fastembed import TextEmbedding  # Heavy import, so only when used.

        self._model: Any = TextEmbedding(MODEL_NAME, cache_dir=cache_dir)

    def _passages(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = self._model.passage_embed(list(texts), batch_size=BATCH_SIZE)
        return [vector.tolist() for vector in vectors]

    def _query(self, text: str) -> list[float]:
        return next(iter(self._model.query_embed(text))).tolist()  # type: ignore[no-any-return]

    async def embed_passages(self, texts: Sequence[str]) -> list[list[float]]:
        return await asyncio.to_thread(self._passages, texts)

    async def embed_query(self, text: str) -> list[float]:
        return await asyncio.to_thread(self._query, text)


class StubEmbedder:
    """Deterministic bag-of-words vectors for tests: shared words mean similar vectors."""

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * EMBEDDING_DIM
        vector[0] = 0.05  # Keeps an empty text from producing a zero vector.
        for word in _WORD.findall(text.lower()):
            digest = hashlib.blake2b(word.encode(), digest_size=4).digest()
            vector[1 + int.from_bytes(digest) % (EMBEDDING_DIM - 1)] += 1.0
        norm = math.sqrt(sum(value * value for value in vector))
        return [value / norm for value in vector]

    async def embed_passages(self, texts: Sequence[str]) -> list[list[float]]:
        return [self.embed(text) for text in texts]

    async def embed_query(self, text: str) -> list[float]:
        return self.embed(text)


def build_embedder(settings: Settings) -> Embedder:
    return StubEmbedder() if settings.embedder == "stub" else FastEmbedder()

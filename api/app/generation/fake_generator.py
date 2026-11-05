from collections.abc import Sequence

from app.rag.prompt import citation_label, sentence_blocks
from app.rag.types import GeneratedCitation, Generation, RetrievedPassage, Segment

_CITED_PASSAGES = 2


class FakeGenerator:
    """Deterministic and offline: quotes the first sentence of the top passages."""

    async def generate(
        self,
        question: str,  # noqa: ARG002 - part of the Generator protocol
        passages: Sequence[RetrievedPassage],
    ) -> Generation:
        segments = []
        for index, passage in enumerate(passages[:_CITED_PASSAGES]):
            first = sentence_blocks(passage.text)[0]
            segments.append(Segment(f"According to {citation_label(passage)}: "))
            segments.append(Segment(first, (GeneratedCitation(index, first),)))
            segments.append(Segment(" "))
        return Generation("answered", tuple(segments))

    async def aclose(self) -> None:
        return None

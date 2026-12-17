import logging
from collections.abc import Sequence
from typing import Any

import anthropic

from app.config import Settings
from app.errors import (
    GenerationFailedError,
    GenerationRateLimitedError,
    GenerationUnavailableError,
)
from app.logging_config import log_event
from app.rag.prompt import build_request
from app.rag.types import GeneratedCitation, Generation, RetrievedPassage, Segment

logger = logging.getLogger(__name__)
_DEFAULT_RETRY_AFTER = "30"


def _segments(message: Any) -> tuple[Segment, ...]:
    blocks = [block for block in message.content if block.type == "text"]
    if message.stop_reason == "max_tokens" and blocks:
        blocks = blocks[:-1]  # The last block may stop mid-sentence.
    segments = []
    for block in blocks:
        citations = tuple(
            GeneratedCitation(citation.search_result_index, citation.cited_text)
            for citation in block.citations or ()
            if citation.type == "search_result_location"
        )
        segments.append(Segment(block.text, citations))
    return tuple(segments)


class AnthropicGenerator:
    def __init__(self, settings: Settings, client: Any = None) -> None:
        self._model = settings.anthropic_model
        self._effort = settings.anthropic_effort
        self._client = client or anthropic.AsyncAnthropic(
            api_key=settings.anthropic_api_key.get_secret_value(),
            timeout=settings.anthropic_timeout_seconds,
            max_retries=2,
        )

    async def generate(
        self, question: str, passages: Sequence[RetrievedPassage]
    ) -> Generation:
        request = build_request(
            question, passages, model=self._model, effort=self._effort
        )
        try:
            async with self._client.beta.messages.stream(**request) as stream:
                message = await stream.get_final_message()
        except anthropic.RateLimitError as exc:
            retry_after = exc.response.headers.get("retry-after", _DEFAULT_RETRY_AFTER)
            raise GenerationRateLimitedError(
                "The answer service is busy. Try again shortly.",
                headers={"Retry-After": retry_after},
            ) from exc
        except anthropic.APIConnectionError as exc:  # Includes APITimeoutError.
            raise GenerationUnavailableError(
                "The answer service can't be reached. Try Search instead."
            ) from exc
        except anthropic.APIStatusError as exc:
            log_event(
                logger, logging.ERROR, "generation_failed", status=exc.status_code
            )
            raise GenerationFailedError("The answer service failed.") from exc
        if message.stop_reason == "refusal":
            log_event(logger, logging.WARNING, "generation_refused")
            return Generation("refused")
        return Generation("answered", _segments(message))

    async def aclose(self) -> None:
        await self._client.close()

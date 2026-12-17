from types import SimpleNamespace
from typing import Any

import anthropic
import httpx2
import pytest
from pydantic import SecretStr

from app.config import Settings
from app.errors import (
    AppError,
    GenerationFailedError,
    GenerationRateLimitedError,
    GenerationUnavailableError,
)
from app.generation.anthropic_generator import AnthropicGenerator
from app.generation.fake_generator import FakeGenerator
from app.rag.citations import validate_citations
from app.rag.types import GeneratedCitation, Segment
from tests.factories import passage

pytestmark = pytest.mark.unit
REQUEST = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")


def test_validate_numbers_and_dedupes_citations() -> None:
    items = [passage(), passage("Second passage. More.")]
    result = validate_citations(
        [
            Segment(
                "Seven feet ",
                (GeneratedCitation(0, "Ceilings shall be at least 7 feet."),),
            ),
            Segment(
                "again.",
                (GeneratedCitation(0, " Ceilings shall be  at least 7 feet. "),),
            ),
            Segment(" Also", (GeneratedCitation(1, "Second passage."),)),
        ],
        items,
    )
    assert [c.number for c in result.citations] == [1, 2]
    assert result.text == "Seven feet[1] again.[1] Also[2]"


@pytest.mark.parametrize(
    "citation",
    [
        GeneratedCitation(-1, "x"),
        GeneratedCitation(5, "x"),
        GeneratedCitation(0, "   "),
        GeneratedCitation(0, "absent"),
    ],
)
def test_invalid_citations_are_dropped(citation: GeneratedCitation) -> None:
    result = validate_citations([Segment("Claim.", (citation,))], [passage()])
    assert result.citations == []
    assert result.text == ""


async def test_fake_generator_quotes_first_sentences() -> None:
    items = [passage(), passage("Other rule applies. Detail.", section_id=None)]
    generation = await FakeGenerator().generate("q", items)
    result = validate_citations(generation.segments, items)
    assert generation.status == "answered"
    assert [c.quote for c in result.citations] == [
        "R305.1 Minimum height.",
        "Other rule applies.",
    ]
    await FakeGenerator().aclose()


class FakeStream:
    def __init__(self, outcome: Any) -> None:
        self.outcome = outcome

    async def __aenter__(self) -> FakeStream:
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def get_final_message(self) -> Any:
        return self.outcome


class FakeClient:
    def __init__(self, outcome: Any) -> None:
        self.requests: list[dict[str, Any]] = []
        self.outcome = outcome
        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self._stream))
        self.closed = False

    def _stream(self, **request: Any) -> FakeStream:
        self.requests.append(request)
        return FakeStream(self.outcome)

    async def close(self) -> None:
        self.closed = True


def _message(stop_reason: str, blocks: list[Any]) -> Any:
    return SimpleNamespace(stop_reason=stop_reason, content=blocks)


def _text(text: str, *citations: Any) -> Any:
    return SimpleNamespace(type="text", text=text, citations=list(citations) or None)


def _cite(index: int, quote: str) -> Any:
    return SimpleNamespace(
        type="search_result_location", search_result_index=index, cited_text=quote
    )


def _generator(outcome: Any) -> tuple[AnthropicGenerator, FakeClient]:
    client = FakeClient(outcome)
    settings = Settings(
        anthropic_api_key=SecretStr("k"),
        anthropic_effort="low",
        anthropic_model="claude-sonnet-5-5",
    )
    return AnthropicGenerator(settings, client=client), client


async def test_anthropic_generator_maps_citations() -> None:
    message = _message(
        "end_turn",
        [
            SimpleNamespace(type="thinking", thinking=""),
            _text("Seven feet", _cite(0, "Ceilings shall be at least 7 feet.")),
            _text(".", SimpleNamespace(type="web_search_result_location")),
        ],
    )
    generator, client = _generator(message)
    generation = await generator.generate("How high?", [passage()])
    assert generation.status == "answered"
    assert generation.segments[0].citations == (
        GeneratedCitation(0, "Ceilings shall be at least 7 feet."),
    )
    assert generation.segments[1].citations == ()
    assert client.requests[0]["model"] == "claude-sonnet-5-5"
    assert client.requests[0]["output_config"] == {"effort": "low"}
    await generator.aclose()
    assert client.closed


async def test_max_tokens_keeps_only_complete_citations() -> None:
    message = _message(
        "max_tokens", [_text("Done", _cite(0, "x")), _text("Half", _cite(0, "y"))]
    )
    generation = await _generator(message)[0].generate("q", [passage()])
    assert [segment.text for segment in generation.segments] == ["Done"]


async def test_refusal_returns_refused() -> None:
    generation = await _generator(_message("refusal", []))[0].generate("q", [passage()])
    assert generation.status == "refused"


def _status_error(
    cls: type[anthropic.APIStatusError],
    status: int,
    headers: dict[str, str] | None = None,
) -> anthropic.APIStatusError:
    response = httpx2.Response(status, headers=headers or {}, request=REQUEST)
    return cls("error", response=response, body=None)


@pytest.mark.parametrize(
    ("error", "expected", "status"),
    [
        (
            _status_error(anthropic.RateLimitError, 429, {"retry-after": "12"}),
            GenerationRateLimitedError,
            503,
        ),
        (
            anthropic.APIConnectionError(request=REQUEST),
            GenerationUnavailableError,
            503,
        ),
        (anthropic.APITimeoutError(request=REQUEST), GenerationUnavailableError, 503),
        (_status_error(anthropic.InternalServerError, 500), GenerationFailedError, 502),
        (_status_error(anthropic.BadRequestError, 400), GenerationFailedError, 502),
    ],
)
async def test_anthropic_errors_map_to_status(
    error: Exception, expected: type[AppError], status: int
) -> None:
    with pytest.raises(expected) as raised:
        await _generator(error)[0].generate("q", [passage()])
    assert raised.value.status_code == status
    if expected is GenerationRateLimitedError:
        assert raised.value.headers == {"Retry-After": "12"}

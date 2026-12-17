import httpx
import pytest
from fastapi import FastAPI

from app.errors import GenerationRateLimitedError
from app.rag.types import GeneratedCitation, Generation, Segment
from app.services.answers import ANSWER_NOTICE

pytestmark = pytest.mark.api
CEILING = "What is the minimum ceiling height for habitable rooms in a dwelling?"


class ScriptedGenerator:
    def __init__(self, generation: Generation | Exception) -> None:
        self.generation = generation
        self.calls = 0

    async def generate(self, question: str, passages: object) -> Generation:  # noqa: ARG002 - matches the protocol
        self.calls += 1
        if isinstance(self.generation, Exception):
            raise self.generation
        return self.generation

    async def aclose(self) -> None:
        return None


async def test_answer_cites_irc_r305(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/v1/answers", json={"question": CEILING, "corpora": ["irc-2021"]}
    )
    body = response.json()
    assert response.status_code == 200
    assert body["answer_status"] == "answered"
    assert body["citations"][0]["section_id"].startswith("R305")
    assert "[1]" in body["answer_text"]


async def test_notice_present_on_answered(client: httpx.AsyncClient) -> None:
    body = (await client.post("/api/v1/answers", json={"question": CEILING})).json()
    assert body["notice"] == ANSWER_NOTICE


async def test_citation_quote_is_substring_of_passage(
    client: httpx.AsyncClient,
) -> None:
    body = (await client.post("/api/v1/answers", json={"question": CEILING})).json()
    for citation in body["citations"]:
        passage = (
            await client.get(f"/api/v1/passages/{citation['passage_id']}")
        ).json()
        assert citation["quote"] in passage["text"]
        assert citation["page_start"] == passage["page_start"]


async def test_off_topic_question_is_insufficient(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/v1/answers", json={"question": "What is the capital of France?"}
    )
    body = response.json()
    assert response.status_code == 200
    assert body["answer_status"] == "insufficient_evidence"
    assert body["answer_text"] is None
    assert body["notice"] is None


async def test_low_score_skips_generator(
    app: FastAPI, client: httpx.AsyncClient
) -> None:
    generator = ScriptedGenerator(Generation("answered"))
    app.state.generator = generator
    await client.post(
        "/api/v1/answers", json={"question": "What is the capital of France?"}
    )
    assert generator.calls == 0


async def test_answer_drops_citation_outside_retrieved_set(
    app: FastAPI, client: httpx.AsyncClient
) -> None:
    app.state.generator = ScriptedGenerator(
        Generation(
            "answered",
            (
                Segment("Seven feet.", (GeneratedCitation(0, "at least 7 feet"),)),
                Segment(" Invented.", (GeneratedCitation(99, "anything"),)),
            ),
        )
    )
    body = (await client.post("/api/v1/answers", json={"question": CEILING})).json()
    assert body["answer_status"] == "answered"
    assert [citation["number"] for citation in body["citations"]] == [1]
    assert body["answer_text"] == "Seven feet.[1] Invented."


async def test_answer_becomes_insufficient_when_no_valid_citation(
    app: FastAPI, client: httpx.AsyncClient
) -> None:
    app.state.generator = ScriptedGenerator(
        Generation(
            "answered",
            (Segment("Uncited claim.", (GeneratedCitation(0, "not in the passage"),)),),
        )
    )
    body = (await client.post("/api/v1/answers", json={"question": CEILING})).json()
    assert body["answer_status"] == "insufficient_evidence"
    assert body["citations"] == []
    assert body["passages"]


async def test_refusal_returns_unavailable_and_is_saved(
    app: FastAPI, client: httpx.AsyncClient
) -> None:
    app.state.generator = ScriptedGenerator(Generation("refused"))
    body = (await client.post("/api/v1/answers", json={"question": CEILING})).json()
    assert body["answer_status"] == "unavailable"
    history = (await client.get("/api/v1/questions")).json()
    assert history["items"][0]["answer_status"] == "unavailable"


async def test_generation_error_saves_nothing(
    app: FastAPI, client: httpx.AsyncClient
) -> None:
    app.state.generator = ScriptedGenerator(
        GenerationRateLimitedError("busy", headers={"Retry-After": "7"})
    )
    response = await client.post("/api/v1/answers", json={"question": CEILING})
    assert response.status_code == 503
    assert response.headers["retry-after"] == "7"
    assert response.json()["error"]["code"] == "generation_rate_limited"
    assert (await client.get("/api/v1/questions")).json()["total"] == 0


async def test_history_lists_newest_first(client: httpx.AsyncClient) -> None:
    for question in ("First question about ceilings", CEILING):
        await client.post("/api/v1/answers", json={"question": question})
    items = (await client.get("/api/v1/questions")).json()["items"]
    assert [item["question"] for item in items] == [
        CEILING,
        "First question about ceilings",
    ]

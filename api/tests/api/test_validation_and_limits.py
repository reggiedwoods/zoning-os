import httpx
import pytest

pytestmark = pytest.mark.api


@pytest.mark.parametrize(
    ("question", "status"),
    [("ab", 422), ("abc", 200), ("x" * 1000, 200), ("x" * 1001, 422), ("  ab  ", 422)],
)
async def test_question_length_bounds(
    client: httpx.AsyncClient, question: str, status: int
) -> None:
    response = await client.post("/api/v1/answers", json={"question": question})
    assert response.status_code == status
    if status == 422:
        assert response.json()["error"]["code"] == "validation_error"


async def test_question_control_chars_stripped(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/v1/answers", json={"question": "\x00\x1bceiling height\x07"}
    )
    assert response.status_code == 200
    history = (await client.get("/api/v1/questions")).json()["items"]
    assert history[0]["question"] == "ceiling height"


async def test_extra_field_rejected(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/v1/answers", json={"question": "ceiling height", "model": "other"}
    )
    assert response.status_code == 422


async def test_unknown_corpus_returns_422(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/v1/search", json={"query": "ceiling height", "corpora": ["nec-2020"]}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "unknown_corpus"


async def test_unknown_corpus_query_param_returns_422(
    client: httpx.AsyncClient,
) -> None:
    response = await client.get("/api/v1/documents", params={"corpus": "nec-2020"})
    assert response.json()["error"]["code"] == "unknown_corpus"


async def test_empty_and_duplicate_corpora(client: httpx.AsyncClient) -> None:
    every = await client.post(
        "/api/v1/search", json={"query": "board of appeal", "corpora": []}
    )
    twice = await client.post(
        "/api/v1/search",
        json={
            "query": "board of appeal",
            "corpora": ["boston-zoning", "boston-zoning"],
        },
    )
    assert every.status_code == twice.status_code == 200
    assert {hit["corpus"] for hit in twice.json()["passages"]} == {"boston-zoning"}


@pytest.mark.parametrize("limit", [0, 21, "5"])
async def test_search_limit_bounds(client: httpx.AsyncClient, limit: object) -> None:
    response = await client.post(
        "/api/v1/search", json={"query": "ceiling", "limit": limit}
    )
    assert response.status_code == 422


async def test_answers_rate_limited_after_10(client: httpx.AsyncClient) -> None:
    statuses = [
        (
            await client.post("/api/v1/answers", json={"question": "capital of France"})
        ).status_code
        for _ in range(11)
    ]
    assert statuses[:10] == [200] * 10
    assert statuses[10] == 429
    limited = await client.post(
        "/api/v1/answers", json={"question": "capital of France"}
    )
    assert limited.json()["error"]["code"] == "rate_limited"
    assert int(limited.headers["retry-after"]) >= 1


async def test_body_over_16kb_returns_413(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/v1/answers",
        content=b'{"question": "' + b"x" * 17_000 + b'"}',
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "payload_too_large"


async def test_non_json_post_415(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/v1/search",
        content=b"query=ceiling",
        headers={"Content-Type": "text/plain"},
    )
    assert response.status_code == 415
    assert response.json()["error"]["code"] == "unsupported_media_type"


async def test_pagination_bounds(client: httpx.AsyncClient) -> None:
    assert (
        await client.get("/api/v1/questions", params={"page": 0})
    ).status_code == 422
    assert (
        await client.get("/api/v1/questions", params={"page": 10_001})
    ).status_code == 422

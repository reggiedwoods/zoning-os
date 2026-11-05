import httpx
import pytest

pytestmark = pytest.mark.api


async def _search(
    client: httpx.AsyncClient, query: str, **extra: object
) -> list[dict[str, object]]:
    response = await client.post("/api/v1/search", json={"query": query, **extra})
    assert response.status_code == 200
    passages: list[dict[str, object]] = response.json()["passages"]
    return passages


async def test_exact_section_token_ranks_first(client: httpx.AsyncClient) -> None:
    passages = await _search(client, "What does R305.1 say?")
    assert passages[0]["section_id"] == "R305.1"


async def test_boston_section_token(client: httpx.AsyncClient) -> None:
    passages = await _search(client, "Explain section 6-2", corpora=["boston-zoning"])
    assert passages[0]["section_id"] == "6-2"
    assert str(passages[0]["source_url"]).startswith("https://library.municode.com/")


async def test_corpus_filter(client: httpx.AsyncClient) -> None:
    passages = await _search(client, "occupant load", corpora=["ibc-2021"])
    assert passages
    assert {passage["corpus"] for passage in passages} == {"ibc-2021"}


async def test_stopword_query_still_returns_vector_hits(
    client: httpx.AsyncClient,
) -> None:
    passages = await _search(client, "the and of")
    assert passages  # The keyword list is empty; the vector list still ranks.


async def test_search_sql_injection_payload_is_inert(client: httpx.AsyncClient) -> None:
    passages = await _search(client, "'; DROP TABLE passages; --")
    assert isinstance(passages, list)
    assert await _search(client, "ceiling height")


async def test_running_headers_are_not_indexed(client: httpx.AsyncClient) -> None:
    passages = await _search(client, "ceiling height", limit=20)
    assert all("SAMPLE RESIDENTIAL CODE" not in str(p["text"]) for p in passages)


async def test_corpora_report_ready(client: httpx.AsyncClient) -> None:
    corpora = (await client.get("/api/v1/corpora")).json()["items"]
    assert {corpus["id"]: corpus["status"] for corpus in corpora} == {
        "ibc-2021": "ready",
        "irc-2021": "ready",
        "ma-225cmr22": "ready",
        "boston-zoning": "ready",
    }
    labels = {corpus["id"]: corpus["label"] for corpus in corpora}
    assert "225 CMR 22 amendments" in labels["ma-225cmr22"]


async def test_documents_and_page_viewer(client: httpx.AsyncClient) -> None:
    documents = (
        await client.get("/api/v1/documents", params={"corpus": "irc-2021"})
    ).json()
    assert documents["total"] == 1
    document = documents["items"][0]
    assert document["passage_count"] > 0
    page = (await client.get(f"/api/v1/documents/{document['id']}/pages/2")).json()
    assert "Minimum height" in page["text"]
    assert page["page_count"] == 3


@pytest.mark.parametrize("page_number", [0, 4])
async def test_page_out_of_range_404(
    client: httpx.AsyncClient, page_number: int
) -> None:
    documents = (
        await client.get("/api/v1/documents", params={"corpus": "irc-2021"})
    ).json()
    document_id = documents["items"][0]["id"]
    response = await client.get(f"/api/v1/documents/{document_id}/pages/{page_number}")
    assert response.status_code == 404


async def test_passage_detail_has_neighbors(client: httpx.AsyncClient) -> None:
    hit = (await _search(client, "R305.1"))[0]
    detail = (await client.get(f"/api/v1/passages/{hit['id']}")).json()
    assert detail["previous_id"] is not None
    assert detail["citation_label"].startswith("IRC 2021 §R305.1")
    missing = await client.get("/api/v1/passages/00000000-0000-7000-8000-000000000000")
    assert missing.status_code == 404


async def test_boston_page_has_label_and_link(client: httpx.AsyncClient) -> None:
    documents = (
        await client.get("/api/v1/documents", params={"corpus": "boston-zoning"})
    ).json()
    document_id = documents["items"][0]["id"]
    page = (await client.get(f"/api/v1/documents/{document_id}/pages/1")).json()
    assert page["label"] == "Section 1-1. Districts Established."
    assert page["source_url"].endswith("nodeId=ART1_S1-1")

import httpx
import pytest

from tests.factories import ALEX, DANA, LUIS

pytestmark = pytest.mark.api


async def test_health_needs_no_identity(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/health", headers={"X-User-Id": ""})
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_users_lists_seeded_identities(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/users")
    names = [user["name"] for user in response.json()["items"]]
    assert names == ["Alex Admin", "Dana Employee", "Luis Ortiz", "Mei Chen"]


@pytest.mark.parametrize(
    "header", ["", "not-a-uuid", "00000000-0000-7000-8000-000000000000"]
)
async def test_unknown_user_401(client: httpx.AsyncClient, header: str) -> None:
    response = await client.get("/api/v1/me", headers={"X-User-Id": header})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


async def test_me_returns_current_user(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/me")
    assert response.json() == {
        "id": str(DANA),
        "name": "Dana Employee",
        "role": "employee",
    }


async def test_admin_route_forbidden_for_employee(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/admin/ingestion-runs")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


async def test_admin_route_401_without_user(client: httpx.AsyncClient) -> None:
    response = await client.get(
        "/api/v1/admin/ingestion-runs", headers={"X-User-Id": ""}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


async def test_admin_sees_one_run_per_document(client: httpx.AsyncClient) -> None:
    response = await client.get(
        "/api/v1/admin/ingestion-runs", headers={"X-User-Id": str(ALEX)}
    )
    assert response.status_code == 200
    runs = {run["source_key"]: run for run in response.json()["items"]}
    assert set(runs) >= {"test-irc", "test-ibc", "test-225cmr22", "test-boston"}
    assert runs["test-boston"]["skipped_nodes"] == ["ART1", "ART2", "ART2_S2-1"]
    assert all(run["duration_seconds"] is not None for run in runs.values())


async def test_other_users_question_returns_404(client: httpx.AsyncClient) -> None:
    asked = await client.post(
        "/api/v1/answers", json={"question": "What is the minimum ceiling height?"}
    )
    question_id = asked.json()["question_id"]
    own = await client.get(f"/api/v1/questions/{question_id}")
    other = await client.get(
        f"/api/v1/questions/{question_id}", headers={"X-User-Id": str(LUIS)}
    )
    assert own.status_code == 200
    assert other.status_code == 404
    assert other.json()["error"]["code"] == "not_found"
    listed = await client.get("/api/v1/questions", headers={"X-User-Id": str(LUIS)})
    assert listed.json()["total"] == 0


async def test_malformed_question_id_404(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/questions/not-a-uuid")
    assert response.status_code == 404

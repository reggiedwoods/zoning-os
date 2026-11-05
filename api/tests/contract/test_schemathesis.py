"""Provider contract: every operation, with generated inputs, matches openapi.json."""

from typing import Any

import pytest
import schemathesis
from hypothesis import HealthCheck, settings
from sqlalchemy.ext.asyncio import AsyncEngine

from app.main import create_app
from tests.api.conftest import make_settings
from tests.factories import DANA

pytestmark = pytest.mark.contract

# The app's own lifespan runs inside Schemathesis's client, against the test database.
schema = schemathesis.openapi.from_asgi("/openapi.json", create_app(make_settings()))


@pytest.fixture(autouse=True)
def database(engine: AsyncEngine) -> AsyncEngine:
    """Migrated, seeded and ingested by the shared fixture before any case runs."""
    return engine


@schema.parametrize()
@settings(
    max_examples=25,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)
def test_api_matches_contract(case: schemathesis.Case[Any]) -> None:
    case.call_and_validate(headers={"X-User-Id": str(DANA)})

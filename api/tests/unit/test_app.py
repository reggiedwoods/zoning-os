import json
import logging
from collections.abc import AsyncIterator

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from pydantic import BaseModel, SecretStr

from app.config import Settings
from app.generation.anthropic_generator import AnthropicGenerator
from app.generation.fake_generator import FakeGenerator
from app.logging_config import JsonFormatter, sanitize
from app.main import build_generator, create_app

pytestmark = pytest.mark.unit


class Echo(BaseModel):
    text: str


def _app(app_env: str = "local") -> FastAPI:
    app = create_app(
        Settings(
            app_env=app_env, log_level="WARNING", web_origin="http://localhost:3100"
        )
    )

    @app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("secret detail")

    @app.post("/echo")
    async def echo(body: Echo) -> Echo:
        return body

    return app


@pytest_asyncio.fixture(loop_scope="session")
async def client() -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=_app(), raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.mark.parametrize("app_env", ["production", "staging", ""])
def test_api_refuses_to_start_outside_local(app_env: str) -> None:
    with pytest.raises(RuntimeError, match="Simulated login"):
        create_app(Settings(app_env=app_env))


async def test_docs_disabled_when_not_local() -> None:
    app = _app("cloudrun-local")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        assert (await client.get("/docs")).status_code == 404
        assert (await client.get("/openapi.json")).status_code == 404


async def test_docs_enabled_locally(client: httpx.AsyncClient) -> None:
    response = await client.get("/docs")
    assert response.status_code == 200
    assert "cdn.jsdelivr.net" in response.headers["content-security-policy"]


@pytest.mark.parametrize("path", ["/api/v1/missing", "/boom"])
async def test_security_headers_on_every_response(
    client: httpx.AsyncClient, path: str
) -> None:
    response = await client.get(path)
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["x-request-id"]


async def test_unexpected_error_returns_generic_500_with_request_id(
    client: httpx.AsyncClient,
) -> None:
    response = await client.get("/boom", headers={"X-Request-ID": "req-12345678"})
    body = response.json()
    assert response.status_code == 500
    assert body == {
        "error": {
            "code": "internal_error",
            "message": "Something went wrong",
            "request_id": "req-12345678",
        }
    }
    assert "secret" not in response.text


async def test_not_found_uses_the_envelope(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/missing")
    assert response.json()["error"]["code"] == "not_found"


async def test_cors_allows_only_web_origin(client: httpx.AsyncClient) -> None:
    allowed = await client.options(
        "/echo",
        headers={
            "Origin": "http://localhost:3100",
            "Access-Control-Request-Method": "POST",
        },
    )
    other = await client.options(
        "/echo",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3100"
    assert "access-control-allow-origin" not in other.headers


async def test_cors_headers_on_generic_500(client: httpx.AsyncClient) -> None:
    response = await client.get("/boom", headers={"Origin": "http://localhost:3100"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:3100"


async def test_non_json_post_415(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/echo", content=b"x", headers={"Content-Type": "text/plain"}
    )
    assert response.status_code == 415


async def test_body_over_16kb_returns_413(client: httpx.AsyncClient) -> None:
    body = json.dumps({"text": "x" * 17_000})
    response = await client.post(
        "/echo", content=body, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "payload_too_large"


async def test_validation_error_does_not_echo_input(client: httpx.AsyncClient) -> None:
    response = await client.post("/echo", json={"text": 5, "secret": "hunter2"})
    assert response.status_code == 422
    assert "hunter2" not in response.text


def test_build_generator_choices() -> None:
    assert isinstance(build_generator(Settings(generator="fake")), FakeGenerator)
    assert isinstance(
        build_generator(Settings(generator=None, anthropic_api_key=SecretStr("k"))),
        AnthropicGenerator,
    )
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        build_generator(
            Settings(generator="anthropic", anthropic_api_key=SecretStr(""))
        )


def test_settings_repr_hides_key() -> None:
    settings = Settings(
        generator=None,
        anthropic_api_key=SecretStr("sk-secret-value"),
        postgres_password=SecretStr("pw"),
    )
    assert "sk-secret-value" not in repr(settings)
    assert settings.resolved_generator == "anthropic"
    assert (
        Settings(generator=None, anthropic_api_key=SecretStr("")).resolved_generator
        == "fake"
    )
    assert settings.database_url.password == "pw"


def test_json_formatter_strips_control_chars() -> None:
    record = logging.LogRecord("t", logging.INFO, "", 0, "line\nforged", None, None)
    record.fields = {"path": "/a\r\nb"}
    entry = json.loads(JsonFormatter().format(record))
    assert entry["message"] == "line forged"
    assert entry["path"] == "/a  b"
    assert sanitize("a\x00b") == "a b"

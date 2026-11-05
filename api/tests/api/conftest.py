import asyncio
from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
import pytest_asyncio
from alembic.config import Config
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from alembic import command
from app.config import Settings
from app.generation.fake_generator import FakeGenerator
from app.ingest.manifest import load_manifest
from app.ingest.sources import LocalSourceStore
from app.main import create_app
from app.rag.embedder import StubEmbedder
from app.seed.__main__ import seed
from app.services.ingestion import prepare, store
from tests.factories import DANA

API_DIR = Path(__file__).resolve().parents[2]
FIXTURES = API_DIR / "tests" / "fixtures"


def make_settings() -> Settings:
    return Settings(
        app_env="local",
        log_level="WARNING",
        postgres_db="zoning_os_test",
        generator="fake",
        embedder="stub",
    )


def _migrate(settings: Settings) -> None:
    config = Config(str(API_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(API_DIR / "alembic"))
    config.attributes["url"] = settings.database_url
    command.downgrade(config, "base")
    command.upgrade(config, "head")


async def ingest_fixtures(session_factory: async_sessionmaker[AsyncSession]) -> None:
    manifest = load_manifest(FIXTURES / "sources.toml")
    sources = LocalSourceStore(FIXTURES / "pdfs")
    for source in manifest.sources:
        prepared = await prepare(
            source, await sources.read(source.file), StubEmbedder()
        )
        await store(session_factory, prepared)


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def engine() -> AsyncIterator[AsyncEngine]:
    settings = make_settings()
    await asyncio.to_thread(_migrate, settings)  # env.py runs its own event loop.
    await seed(settings)
    engine = create_async_engine(settings.database_url, hide_parameters=True)
    await ingest_fixtures(async_sessionmaker(engine, expire_on_commit=False))
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(loop_scope="session")
async def session_factory(
    engine: AsyncEngine,
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """Every test runs inside one transaction that is rolled back at the end."""
    async with engine.connect() as connection:
        transaction = await connection.begin()
        yield async_sessionmaker(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        await transaction.rollback()


@pytest.fixture
def app(session_factory: async_sessionmaker[AsyncSession]) -> FastAPI:
    app = create_app(make_settings())
    app.state.session_factory = session_factory
    app.state.embedder = StubEmbedder()
    app.state.generator = FakeGenerator()
    return app


@pytest_asyncio.fixture(loop_scope="session")
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"X-User-Id": str(DANA)},
    ) as client:
        yield client

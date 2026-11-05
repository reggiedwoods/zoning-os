from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import ALLOWED_APP_ENVS, Settings, get_settings
from app.errors import register_error_handlers
from app.generation.anthropic_generator import AnthropicGenerator
from app.generation.base import Generator
from app.generation.fake_generator import FakeGenerator
from app.logging_config import configure_logging
from app.middleware import RequestContextMiddleware, RequestGuardMiddleware
from app.rag.embedder import build_embedder
from app.rate_limit import limiter
from app.routers import (
    admin,
    answers,
    corpora,
    documents,
    health,
    passages,
    questions,
    search,
    users,
)

ROUTERS = (
    health,
    users,
    corpora,
    documents,
    passages,
    search,
    answers,
    questions,
    admin,
)


def build_generator(settings: Settings) -> Generator:
    if settings.resolved_generator == "anthropic":
        if not settings.anthropic_api_key.get_secret_value():
            raise RuntimeError("GENERATOR=anthropic needs ANTHROPIC_API_KEY")
        return AnthropicGenerator(settings)
    return FakeGenerator()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: Settings = app.state.settings
    engine = create_async_engine(
        settings.database_url, pool_pre_ping=True, hide_parameters=True
    )
    app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
    app.state.embedder = build_embedder(settings)
    app.state.generator = build_generator(settings)
    try:
        yield
    finally:
        await app.state.generator.aclose()
        await engine.dispose()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    if settings.app_env not in ALLOWED_APP_ENVS:
        # Login is simulated: anyone can act as anyone, so refuse anywhere else.
        raise RuntimeError("Simulated login is only allowed when APP_ENV is local")
    configure_logging(settings.log_level)

    app = FastAPI(
        title="zoning-os API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.is_local else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.is_local else None,
    )
    app.state.settings = settings
    app.state.limiter = limiter

    # Added innermost first. CORS is outermost so every response, the generic 500
    # included, carries CORS headers; the context middleware adds security headers
    # itself, including to that 500.
    app.add_middleware(RequestGuardMiddleware)
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.web_origin],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-User-Id", "X-Request-ID"],
        expose_headers=["X-Request-ID", "Retry-After"],
        allow_credentials=False,
    )
    register_error_handlers(app)

    api = APIRouter(prefix="/api/v1")
    for module in ROUTERS:
        api.include_router(module.router)
    app.include_router(api)
    return app

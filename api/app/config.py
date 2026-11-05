from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

# Cloud Run mounts Secret Manager secrets as files; compose `secrets:` simulates it.
_SECRETS_DIR = "/run/secrets"
# Simulated login means anyone can act as anyone, so only local stacks may start.
ALLOWED_APP_ENVS = frozenset({"local", "cloudrun-local"})

GeneratorName = Literal["fake", "anthropic"]
Effort = Literal["low", "medium", "high"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        secrets_dir=_SECRETS_DIR if Path(_SECRETS_DIR).is_dir() else None,
        extra="ignore",
        env_ignore_empty=True,
    )

    app_env: str = "production"
    log_level: str = "INFO"
    web_origin: str = "http://localhost:3100"

    postgres_host: str = "db"
    postgres_port: int = 5432
    postgres_user: str = "zoning_os"
    postgres_password: SecretStr = SecretStr("")
    postgres_db: str = "zoning_os"

    generator: GeneratorName | None = None
    anthropic_api_key: SecretStr = SecretStr("")
    anthropic_model: str = "claude-sonnet-5-5"
    anthropic_effort: Effort = "medium"
    anthropic_timeout_seconds: float = 60.0

    embedder: Literal["fastembed", "stub"] = "fastembed"
    # bge-small scores on-topic questions 0.74 and up, off-topic ones about 0.6.
    min_vector_similarity: float = 0.65

    source_store: Literal["local", "gcs"] = "local"
    source_dir: str = "/data/source"
    source_bucket: str = "zoning-os-sources"
    storage_emulator_host: str | None = None
    manifest_path: str = "/data/sources.toml"

    @property
    def is_local(self) -> bool:
        return self.app_env == "local"

    @property
    def resolved_generator(self) -> GeneratorName:
        """GENERATOR wins; without it, a key means Anthropic and no key means fake."""
        if self.generator:
            return self.generator
        return "anthropic" if self.anthropic_api_key.get_secret_value() else "fake"

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+asyncpg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()

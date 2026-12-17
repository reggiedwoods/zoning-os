import asyncio
from pathlib import Path
from typing import Protocol

from app.config import Settings


class SourceStore(Protocol):
    async def read(self, name: str) -> bytes: ...


class LocalSourceStore:
    def __init__(self, root: Path) -> None:
        self._root = root.resolve()

    async def read(self, name: str) -> bytes:
        path = (self._root / name).resolve()
        if not path.is_relative_to(self._root):  # A manifest can't reach outside.
            raise ValueError(f"source outside {self._root}")
        return await asyncio.to_thread(path.read_bytes)


class GcsSourceStore:
    """Reads gs://<bucket>/<name>. STORAGE_EMULATOR_HOST points it at fake-gcs-server."""

    def __init__(self, bucket: str, emulator_host: str | None = None) -> None:
        from google.auth.credentials import AnonymousCredentials  # Cloudrun stack only.
        from google.cloud import storage

        client = (
            # google-auth ships no type hints for AnonymousCredentials.
            storage.Client(project="local", credentials=AnonymousCredentials())  # type: ignore[no-untyped-call]
            if emulator_host
            else storage.Client()
        )
        self._bucket = client.bucket(bucket)

    async def read(self, name: str) -> bytes:
        blob = self._bucket.blob(name)
        return await asyncio.to_thread(blob.download_as_bytes)


def build_source_store(
    settings: Settings, source_dir: Path | None = None
) -> SourceStore:
    if settings.source_store == "gcs":
        return GcsSourceStore(settings.source_bucket, settings.storage_emulator_host)
    return LocalSourceStore(source_dir or Path(settings.source_dir))

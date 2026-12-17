"""Ingestion job: python -m app.ingest [--manifest PATH] [--source-dir DIR] [--corpus ID]."""

import argparse
import asyncio
import logging
import sys
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import Settings, get_settings
from app.ingest.manifest import load_manifest
from app.ingest.sources import build_source_store
from app.logging_config import configure_logging, log_event
from app.models import utc_now
from app.rag.embedder import build_embedder
from app.services.ingestion import (
    prepare,
    record_failure,
    record_skipped,
    sha256_of,
    store,
)

logger = logging.getLogger("app.ingest")


@dataclass(frozen=True)
class Options:
    manifest: Path
    source_dir: Path | None = None
    corpus: str | None = None
    force: bool = False


async def run(settings: Settings, options: Options) -> int:
    manifest = load_manifest(options.manifest)
    store_ = build_source_store(settings, options.source_dir)
    embedder = build_embedder(settings)
    engine = create_async_engine(settings.database_url, hide_parameters=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    failures = 0
    try:
        for source in manifest.sources:
            if options.corpus and source.corpus != options.corpus:
                continue
            started_at = utc_now()
            try:
                data = await store_.read(source.file)
                if not options.force and await record_skipped(
                    session_factory, source, sha256_of(data), started_at
                ):
                    continue
                prepared = await prepare(source, data, embedder, force=options.force)
                status = await store(session_factory, prepared)
            except Exception as exc:  # One bad source mustn't stop the others.
                failures += 1
                await record_failure(session_factory, source, exc, started_at)
                continue
            log_event(
                logger,
                logging.INFO,
                "source_done",
                source_key=source.source_key,
                status=status,
            )
    finally:
        await engine.dispose()
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    configure_logging(settings.log_level)
    parser = argparse.ArgumentParser(prog="python -m app.ingest")
    parser.add_argument("--manifest", type=Path, default=Path(settings.manifest_path))
    parser.add_argument("--source-dir", type=Path, default=None)
    parser.add_argument("--corpus", default=None)
    parser.add_argument(
        "--force", action="store_true", help="re-ingest unchanged files too"
    )
    args = parser.parse_args(argv)
    options = Options(args.manifest, args.source_dir, args.corpus, args.force)
    return asyncio.run(run(settings, options))


if __name__ == "__main__":
    sys.exit(main())

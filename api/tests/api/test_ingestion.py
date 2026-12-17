import asyncio
from collections.abc import AsyncIterator
from pathlib import Path

import pypdfium2
import pytest
import pytest_asyncio
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.ingest.__main__ import Options, run
from app.ingest.manifest import Source
from app.models import Document, IngestionRun, Passage, RunStatus
from app.rag.embedder import StubEmbedder
from app.services.ingestion import (
    prepare,
    record_failure,
    record_skipped,
    sha256_of,
    store,
)
from tests.api.conftest import FIXTURES, make_settings

pytestmark = pytest.mark.api
KEY = "test-reingest"


def _source(file: str = "sample-irc.pdf") -> Source:
    return Source(
        corpus="irc-2021",
        source_key=KEY,
        title="Reingest",
        edition="test",
        file=file,
        format="pdf",
    )


@pytest_asyncio.fixture(loop_scope="session")
async def committed(
    engine: AsyncEngine,
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """These tests need real commits, so they clean up after themselves."""
    factory = async_sessionmaker(engine, expire_on_commit=False)
    yield factory
    async with factory() as session, session.begin():
        await session.execute(delete(Document).where(Document.source_key == KEY))
        await session.execute(
            delete(IngestionRun).where(IngestionRun.source_key == KEY)
        )


async def _passage_counts(
    factory: async_sessionmaker[AsyncSession],
) -> list[tuple[str, int]]:
    async with factory() as session:
        rows = await session.execute(
            select(Document.sha256, func.count(Passage.id))
            .join(Passage, Passage.document_id == Document.id)
            .where(Document.source_key == KEY)
            .group_by(Document.sha256)
        )
        return [(sha, count) for sha, count in rows.all()]


def _variant(text: bytes) -> bytes:
    # A changed copy of the same PDF: bytes after %%EOF don't change the pages.
    return (FIXTURES / "pdfs" / "sample-irc.pdf").read_bytes() + text


async def test_reingest_same_sha_is_noop(
    committed: async_sessionmaker[AsyncSession],
) -> None:
    data = _variant(b"\n% first")
    first = await store(committed, await prepare(_source(), data, StubEmbedder()))
    before = await _passage_counts(committed)
    second = await store(committed, await prepare(_source(), data, StubEmbedder()))
    assert (first, second) == (RunStatus.SUCCEEDED, RunStatus.SKIPPED)
    assert await _passage_counts(committed) == before


async def test_changed_file_replaced_atomically(
    committed: async_sessionmaker[AsyncSession],
) -> None:
    old = await prepare(_source(), _variant(b"\n% old"), StubEmbedder())
    new = await prepare(_source(), _variant(b"\n% new"), StubEmbedder())
    await store(committed, old)
    observed: list[list[tuple[str, int]]] = []
    task = asyncio.create_task(store(committed, new))
    while not task.done():
        observed.append(await _passage_counts(committed))
    await task
    assert all(len(counts) == 1 for counts in observed)  # Never none, never both.
    assert {sha for counts in observed for sha, _ in counts} <= {old.sha256, new.sha256}
    assert await _passage_counts(committed) == [(new.sha256, len(new.chunks))]


async def test_concurrent_ingest_same_file(
    committed: async_sessionmaker[AsyncSession],
) -> None:
    prepared = await prepare(_source(), _variant(b"\n% race"), StubEmbedder())
    statuses = await asyncio.gather(
        store(committed, prepared), store(committed, prepared)
    )
    assert sorted(statuses) == [RunStatus.SKIPPED, RunStatus.SUCCEEDED]


async def test_corrupt_pdf_marks_run_failed(
    committed: async_sessionmaker[AsyncSession],
) -> None:
    source = _source("corrupt.pdf")
    with pytest.raises(pypdfium2.PdfiumError) as raised:
        await prepare(
            source, (FIXTURES / "pdfs" / "corrupt.pdf").read_bytes(), StubEmbedder()
        )
    await record_failure(committed, source, raised.value)
    async with committed() as session:
        run = await session.scalar(
            select(IngestionRun).where(IngestionRun.source_key == KEY)
        )
    assert run is not None
    assert run.status == RunStatus.FAILED
    assert run.error == type(raised.value).__name__


async def test_record_skipped_only_for_known_files(
    committed: async_sessionmaker[AsyncSession],
) -> None:
    data = _variant(b"\n% skip")
    assert not await record_skipped(committed, _source(), sha256_of(data))
    await store(committed, await prepare(_source(), data, StubEmbedder()))
    assert await record_skipped(committed, _source(), sha256_of(data))


async def test_job_skips_unchanged_and_reports_failures(
    committed: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    (tmp_path / "irc.pdf").write_bytes(_variant(b"\n% job"))
    (tmp_path / "bad.pdf").write_bytes(b"not a pdf")
    manifest = tmp_path / "sources.toml"
    manifest.write_text(
        f'[[sources]]\ncorpus = "irc-2021"\nsource_key = "{KEY}"\ntitle = "T"\n'
        'edition = "e"\nfile = "irc.pdf"\nformat = "pdf"\n'
    )
    settings = make_settings()
    options = Options(manifest, tmp_path)
    assert await run(settings, options) == 0
    assert await run(settings, options) == 0
    assert await run(settings, Options(manifest, tmp_path, force=True)) == 0
    async with committed() as session:
        statuses = list(
            await session.scalars(
                select(IngestionRun.status)
                .where(IngestionRun.source_key == KEY)
                .order_by(IngestionRun.started_at)
            )
        )
    assert statuses == [RunStatus.SUCCEEDED, RunStatus.SKIPPED, RunStatus.SUCCEEDED]
    manifest.write_text(manifest.read_text().replace("irc.pdf", "bad.pdf"))
    assert await run(settings, Options(manifest, tmp_path, "irc-2021")) == 1
    assert await run(settings, Options(manifest, tmp_path, "ibc-2021")) == 0
    async with committed() as session:
        runs = list(
            await session.scalars(
                select(IngestionRun).where(IngestionRun.source_key == KEY)
            )
        )
    assert all(r.finished_at and r.finished_at >= r.started_at for r in runs)

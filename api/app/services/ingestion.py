"""BR-5: ingestion is idempotent by sha256, and a replacement is one transaction."""

import asyncio
import hashlib
import logging
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid7

from sqlalchemy import delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.corpora import CorpusId
from app.ingest.csv_export import load_csv_export
from app.ingest.manifest import Source
from app.ingest.pdf import extract_pages
from app.logging_config import log_event
from app.models import Document, IngestionRun, Page, Passage, RunStatus, utc_now
from app.rag.chunker import Chunk, PageText, chunk_pages
from app.rag.embedder import Embedder

logger = logging.getLogger(__name__)
MIN_PAGE_CHARS = 20
_INSERT_BATCH = 500


@dataclass
class Prepared:
    source: Source
    sha256: str
    pages: list[PageText]
    chunks: list[Chunk]
    embeddings: list[list[float]]
    empty_pages: list[int] = field(default_factory=list)
    skipped_nodes: list[str] = field(default_factory=list)
    started_at: datetime = field(default_factory=utc_now)
    force: bool = False


def _parse(source: Source, data: bytes) -> tuple[list[PageText], list[str]]:
    if source.format == "municode_csv":
        export = load_csv_export(data)
        return export.pages, export.skipped_nodes
    return extract_pages(data), []


async def prepare(
    source: Source, data: bytes, embedder: Embedder, *, force: bool = False
) -> Prepared:
    """Everything slow happens here, before any lock or transaction is taken.

    force re-ingests a file whose sha256 is already stored, for chunker changes.
    """
    started_at = utc_now()
    sha256 = sha256_of(data)
    pages, skipped = await asyncio.to_thread(_parse, source, data)
    chunks = chunk_pages(pages, CorpusId(source.corpus))
    embeddings = await embedder.embed_passages(
        [f"{chunk.heading}. {chunk.text}" for chunk in chunks]
    )
    empty = [
        page.page_number for page in pages if len(page.text.strip()) < MIN_PAGE_CHARS
    ]
    return Prepared(
        source, sha256, pages, chunks, embeddings, empty, skipped, started_at, force
    )


async def _insert_batches(
    session: AsyncSession,
    model: type[Page] | type[Passage],
    rows: list[dict[str, object]],
) -> None:
    for start in range(0, len(rows), _INSERT_BATCH):
        await session.execute(insert(model), rows[start : start + _INSERT_BATCH])


async def _replace_document(session: AsyncSession, prepared: Prepared) -> UUID:
    source = prepared.source
    await session.execute(
        delete(Document).where(Document.source_key == source.source_key)
    )
    document_id = uuid7()
    session.add(
        Document(
            id=document_id,
            corpus=source.corpus,
            source_key=source.source_key,
            title=source.title,
            edition=source.edition,
            sha256=prepared.sha256,
            page_count=max(len(prepared.pages), 1),
        )
    )
    await session.flush()
    await _insert_batches(
        session,
        Page,
        [
            {
                "document_id": document_id,
                "page_number": page.page_number,
                "label": page.label,
                "source_url": page.source_url,
                "text": page.text,
            }
            for page in prepared.pages
        ],
    )
    await _insert_batches(
        session,
        Passage,
        [
            {
                "id": uuid7(),
                "document_id": document_id,
                "ordinal": chunk.ordinal,
                "section_id": chunk.section_id,
                "heading": chunk.heading,
                "page_start": chunk.page_start,
                "page_end": chunk.page_end,
                "text": chunk.text,
                "embedding": embedding,
            }
            for chunk, embedding in zip(
                prepared.chunks, prepared.embeddings, strict=True
            )
        ],
    )
    return document_id


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


async def record_skipped(
    session_factory: async_sessionmaker[AsyncSession],
    source: Source,
    sha256: str,
    started_at: datetime | None = None,
) -> bool:
    """Records a skipped run when this exact file is already ingested (BR-5).

    Checked before parsing or embedding, so an unchanged re-run costs one hash.
    """
    async with session_factory() as session, session.begin():
        document_id = await session.scalar(
            select(Document.id).where(Document.sha256 == sha256)
        )
        if document_id is None:
            return False
        session.add(
            IngestionRun(
                document_id=document_id,
                source_key=source.source_key,
                status=RunStatus.SKIPPED,
                started_at=started_at or utc_now(),
                finished_at=utc_now(),
            )
        )
    log_event(
        logger, logging.INFO, "ingested", source_key=source.source_key, status="skipped"
    )
    return True


async def store(
    session_factory: async_sessionmaker[AsyncSession], prepared: Prepared
) -> RunStatus:
    """Swap the document in under an advisory lock on its source key."""
    source = prepared.source
    async with session_factory() as session, session.begin():
        await session.execute(
            select(func.pg_advisory_xact_lock(func.hashtext(source.source_key)))
        )
        if prepared.force:
            await session.execute(
                delete(Document).where(Document.sha256 == prepared.sha256)
            )
        existing = await session.scalar(
            select(Document.id).where(Document.sha256 == prepared.sha256)
        )
        if existing is not None:
            status, document_id, passages = RunStatus.SKIPPED, existing, 0
        else:
            document_id = await _replace_document(session, prepared)
            status, passages = RunStatus.SUCCEEDED, len(prepared.chunks)
        session.add(
            IngestionRun(
                document_id=document_id,
                source_key=source.source_key,
                status=status,
                empty_pages=prepared.empty_pages,
                skipped_nodes=prepared.skipped_nodes,
                passage_count=passages,
                started_at=prepared.started_at,
                finished_at=utc_now(),
            )
        )
    log_event(
        logger, logging.INFO, "ingested", source_key=source.source_key, status=status
    )
    return status


async def record_failure(
    session_factory: async_sessionmaker[AsyncSession],
    source: Source,
    error: Exception,
    started_at: datetime | None = None,
) -> None:
    async with session_factory() as session, session.begin():
        session.add(
            IngestionRun(
                source_key=source.source_key,
                status=RunStatus.FAILED,
                error=type(error).__name__,
                started_at=started_at or utc_now(),
                finished_at=utc_now(),
            )
        )
    log_event(
        logger,
        logging.ERROR,
        "ingest_failed",
        source_key=source.source_key,
        error_type=type(error).__name__,
    )

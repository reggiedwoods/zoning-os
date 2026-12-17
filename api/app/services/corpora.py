from sqlalchemy.ext.asyncio import AsyncSession

from app.corpora import CORPORA, CorpusId
from app.errors import NotFoundError
from app.rag.types import RetrievedPassage
from app.repositories.base import PageRequest, parse_id
from app.repositories.documents import DocumentRepository
from app.repositories.ingestion_runs import IngestionRunRepository
from app.repositories.passages import PassageRepository
from app.schemas.admin import IngestionRunOut
from app.schemas.common import Page
from app.schemas.corpora import CorpusOut
from app.schemas.documents import DocumentOut, PageOut
from app.schemas.passages import PassageDetail
from app.services.presenters import passage_fields


class CatalogService:
    """Read-only views of what was ingested: corpora, documents, pages, passages."""

    def __init__(self, session: AsyncSession) -> None:
        self._documents = DocumentRepository(session)
        self._passages = PassageRepository(session)
        self._runs = IngestionRunRepository(session)

    async def corpora(self) -> list[CorpusOut]:
        counts = await self._documents.counts_by_corpus()
        result = []
        for corpus_id, info in CORPORA.items():
            documents, passages = counts.get(corpus_id, (0, 0))
            result.append(
                CorpusOut(
                    id=corpus_id,
                    label=info.label,
                    short_label=info.short_label,
                    edition=info.edition,
                    status="ready" if passages else "empty",
                    document_count=documents,
                    passage_count=passages,
                )
            )
        return result

    async def documents(
        self, corpus: CorpusId | None, request: PageRequest
    ) -> Page[DocumentOut]:
        rows, total = await self._documents.list(corpus, request)
        items = [
            DocumentOut.model_validate(
                {**_columns(document), "passage_count": passage_count}
            )
            for document, passage_count in rows
        ]
        return Page(items=items, page=request.page, total=total)

    async def page(self, raw_document_id: str, page_number: int) -> PageOut:
        document_id = parse_id(raw_document_id)
        document = await self._documents.get(document_id) if document_id else None
        page = (
            await self._documents.page(document.id, page_number) if document else None
        )
        if document is None or page is None:
            raise NotFoundError("Page not found")
        return PageOut(
            document_id=document.id,
            document_title=document.title,
            corpus=CorpusId(document.corpus),
            page_number=page.page_number,
            page_count=document.page_count,
            label=page.label,
            source_url=page.source_url,
            text=page.text,
        )

    async def passage(self, raw_passage_id: str) -> PassageDetail:
        passage_id = parse_id(raw_passage_id)
        row = await self._passages.get(passage_id) if passage_id else None
        if row is None:
            raise NotFoundError("Passage not found")
        passage, document, source_url = row
        previous_id, next_id = await self._passages.neighbor_ids(passage)
        retrieved = RetrievedPassage(
            id=passage.id,
            corpus=document.corpus,
            document_id=document.id,
            document_title=document.title,
            section_id=passage.section_id,
            heading=passage.heading,
            page_start=passage.page_start,
            page_end=passage.page_end,
            text=passage.text,
            source_url=source_url,
            score=0.0,
        )
        return PassageDetail(
            **passage_fields(retrieved), previous_id=previous_id, next_id=next_id
        )

    async def ingestion_runs(self) -> list[IngestionRunOut]:
        rows = await self._runs.latest_per_source()
        return [
            IngestionRunOut(
                id=run.id,
                source_key=run.source_key,
                corpus=CorpusId(corpus) if corpus else None,
                document_title=title,
                status=run.status,
                empty_pages=run.empty_pages,
                skipped_nodes=run.skipped_nodes,
                passage_count=run.passage_count,
                started_at=run.started_at,
                finished_at=run.finished_at,
                duration_seconds=(
                    (run.finished_at - run.started_at).total_seconds()
                    if run.finished_at
                    else None
                ),
                error=run.error,
            )
            for run, corpus, title in rows
        ]


def _columns(document: object) -> dict[str, object]:
    return {
        name: getattr(document, name)
        for name in (
            "id",
            "corpus",
            "title",
            "edition",
            "sha256",
            "page_count",
            "ingested_at",
        )
    }

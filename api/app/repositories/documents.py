from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, Page, Passage
from app.repositories.base import PageRequest, paginate


class DocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def counts_by_corpus(self) -> dict[str, tuple[int, int]]:
        passages = (
            select(Passage.document_id, func.count().label("n"))
            .group_by(Passage.document_id)
            .subquery()
        )
        rows = await self._session.execute(
            select(
                Document.corpus,
                func.count(Document.id),
                func.coalesce(func.sum(passages.c.n), 0),
            )
            .outerjoin(passages, passages.c.document_id == Document.id)
            .group_by(Document.corpus)
        )
        return {corpus: (int(docs), int(n)) for corpus, docs, n in rows.all()}

    async def list(
        self, corpus: str | None, request: PageRequest
    ) -> tuple[list[Any], int]:
        passages = (
            select(func.count())
            .where(Passage.document_id == Document.id)
            .scalar_subquery()
            .label("passage_count")
        )
        statement = select(Document, passages).order_by(Document.corpus, Document.title)
        if corpus:
            statement = statement.where(Document.corpus == corpus)
        return await paginate(self._session, statement, request)

    async def get(self, document_id: UUID) -> Document | None:
        return await self._session.get(Document, document_id)

    async def page(self, document_id: UUID, page_number: int) -> Page | None:
        return await self._session.scalar(
            select(Page).where(
                Page.document_id == document_id, Page.page_number == page_number
            )
        )

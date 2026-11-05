from uuid import UUID

from sqlalchemy import Row, and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, Page, Passage


class PassageRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, passage_id: UUID) -> Row[Passage, Document, str | None] | None:
        result = await self._session.execute(
            select(Passage, Document, Page.source_url)
            .join(Document, Document.id == Passage.document_id)
            .outerjoin(
                Page,
                and_(
                    Page.document_id == Passage.document_id,
                    Page.page_number == Passage.page_start,
                ),
            )
            .where(Passage.id == passage_id)
        )
        return result.first()

    async def neighbor_ids(self, passage: Passage) -> tuple[UUID | None, UUID | None]:
        async def at(ordinal: int) -> UUID | None:
            return await self._session.scalar(
                select(Passage.id).where(
                    Passage.document_id == passage.document_id,
                    Passage.ordinal == ordinal,
                )
            )

        return await at(passage.ordinal - 1), await at(passage.ordinal + 1)

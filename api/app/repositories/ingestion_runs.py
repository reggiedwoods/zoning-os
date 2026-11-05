from collections.abc import Sequence

from sqlalchemy import Row, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, IngestionRun


class IngestionRunRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def latest_per_source(
        self,
    ) -> Sequence[Row[IngestionRun, str | None, str | None]]:
        result = await self._session.execute(
            select(IngestionRun, Document.corpus, Document.title)
            .outerjoin(Document, Document.id == IngestionRun.document_id)
            .distinct(IngestionRun.source_key)
            .order_by(IngestionRun.source_key, IngestionRun.started_at.desc())
        )
        return result.all()

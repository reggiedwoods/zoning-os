"""Hybrid retrieval: vector, keyword and exact-section lists fused with RRF in one query."""

from collections.abc import Callable, Sequence
from typing import Any

from sqlalchemy import (
    Boolean,
    Float,
    Select,
    Text,
    and_,
    cast,
    func,
    literal,
    null,
    or_,
    select,
    union_all,
)
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Subquery

from app.models import Document, Page, Passage
from app.rag.chunker import section_token
from app.rag.embedder import Embedder
from app.rag.fusion import CANDIDATES, RRF_K
from app.rag.types import Retrieval, RetrievedPassage

# Without strong semantic similarity, the top passage must hold most of the keywords.
MIN_TERM_COVERAGE = 0.6


def _keyword_query(query: str) -> Any:
    # plainto_tsquery normalizes and escapes the text. Its terms are ANDed; ORing them
    # lets a passage rank on the terms it shares with the question.
    plain = cast(func.plainto_tsquery("english", query), Text)
    return cast(func.replace(plain, " & ", " | "), TSQUERY)


def _ranked(
    inner: Select[Any], order: Callable[[Subquery], Any], *, lexical: bool
) -> Select[Any]:
    sub = inner.subquery()
    similarity = sub.c.similarity if "similarity" in sub.c else null()
    return select(
        sub.c.id.label("pid"),
        func.row_number().over(order_by=order(sub)).label("rank"),
        cast(similarity, Float).label("similarity"),
        literal(lexical, Boolean).label("lexical"),
    )


class RetrievalService:
    def __init__(
        self, session: AsyncSession, embedder: Embedder, min_vector_similarity: float
    ) -> None:
        self._session = session
        self._embedder = embedder
        self._min_similarity = min_vector_similarity

    def _lists(
        self, query: str, vector: list[float], corpora: Sequence[str]
    ) -> list[Select[Any]]:
        in_corpora = Document.corpus.in_(list(corpora))
        base = select(Passage.id).join(Document, Document.id == Passage.document_id)
        distance = Passage.embedding.cosine_distance(vector)
        vector_list = _ranked(
            base.add_columns((1 - distance).label("similarity"))
            .where(in_corpora)
            .order_by(distance)
            .limit(CANDIDATES),
            lambda sub: sub.c.similarity.desc(),
            lexical=False,
        )
        tsquery = _keyword_query(query)
        keyword_list = _ranked(
            base.add_columns(func.ts_rank_cd(Passage.tsv, tsquery).label("kw"))
            .where(in_corpora, Passage.tsv.op("@@")(tsquery))
            .order_by(func.ts_rank_cd(Passage.tsv, tsquery).desc())
            .limit(CANDIDATES),
            lambda sub: sub.c.kw.desc(),
            lexical=True,
        )
        lists = [vector_list, keyword_list]
        token = section_token(query)
        if token:
            lists.append(
                _ranked(
                    base.add_columns(
                        func.length(Passage.section_id).label("len"),
                        Passage.ordinal.label("ordinal"),
                    )
                    .where(
                        in_corpora,
                        or_(
                            Passage.section_id == token,
                            Passage.section_id.like(f"{token}.%"),
                        ),
                    )
                    .order_by(func.length(Passage.section_id), Passage.ordinal)
                    .limit(CANDIDATES),
                    lambda sub: (sub.c.len, sub.c.ordinal),
                    lexical=True,
                )
            )
        return lists

    async def search(self, query: str, corpora: Sequence[str], limit: int) -> Retrieval:
        vector = await self._embedder.embed_query(query)
        candidates = union_all(*self._lists(query, vector, corpora)).subquery()
        score = func.sum(1.0 / (RRF_K + candidates.c.rank)).label("score")
        fused = (
            select(
                candidates.c.pid,
                score,
                func.max(candidates.c.similarity).label("similarity"),
                func.bool_or(candidates.c.lexical).label("lexical"),
            )
            .group_by(candidates.c.pid)
            .order_by(score.desc(), candidates.c.pid)
            .limit(limit)
            .subquery()
        )
        rows = (
            await self._session.execute(
                select(Passage, Document.corpus, Document.title, Page.source_url, fused)
                .join(fused, fused.c.pid == Passage.id)
                .join(Document, Document.id == Passage.document_id)
                .outerjoin(
                    Page,
                    and_(
                        Page.document_id == Passage.document_id,
                        Page.page_number == Passage.page_start,
                    ),
                )
                .order_by(fused.c.score.desc(), Passage.id)
            )
        ).all()
        passages = [
            RetrievedPassage(
                id=row.Passage.id,
                corpus=row.corpus,
                document_id=row.Passage.document_id,
                document_title=row.title,
                section_id=row.Passage.section_id,
                heading=row.Passage.heading,
                page_start=row.Passage.page_start,
                page_end=row.Passage.page_end,
                text=row.Passage.text,
                source_url=row.source_url,
                score=float(row.score),
            )
            for row in rows
        ]
        top = rows[0] if rows else None
        has_evidence = top is not None and (
            (top.similarity or 0.0) >= self._min_similarity
            or await self._term_coverage(query, top.Passage.id) >= MIN_TERM_COVERAGE
        )
        return Retrieval(passages, has_evidence)

    async def _term_coverage(self, query: str, passage_id: object) -> float:
        """Share of the question's keywords that the passage contains.

        One shared word, such as "capital" in "capitalized", isn't evidence.
        """
        lexemes = (
            func.unnest(func.tsvector_to_array(func.to_tsvector("english", query)))
            .table_valued("lexeme")
            .render_derived(name="lexemes")
        )
        matched = func.count().filter(
            Passage.tsv.op("@@")(
                func.to_tsquery("simple", func.quote_literal(lexemes.c.lexeme))
            )
        )
        row = (
            await self._session.execute(
                select(matched, func.count())
                .select_from(Passage, lexemes)
                .where(Passage.id == passage_id)
            )
        ).one()
        found, total = row
        return found / total if total else 0.0

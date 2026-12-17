"""Turns retrieval and storage results into response schemas."""

from typing import Any

from app.corpora import CORPORA, CorpusId
from app.models import Question
from app.rag.citations import ValidCitation
from app.rag.prompt import citation_label
from app.rag.types import RetrievedPassage
from app.schemas.answers import Citation
from app.schemas.passages import PassageHit
from app.schemas.questions import QuestionOut


def passage_fields(passage: RetrievedPassage) -> dict[str, Any]:
    return {
        "id": passage.id,
        "corpus": passage.corpus,
        "corpus_label": CORPORA[CorpusId(passage.corpus)].short_label,
        "document_id": passage.document_id,
        "document_title": passage.document_title,
        "section_id": passage.section_id,
        "heading": passage.heading,
        "page_start": passage.page_start,
        "page_end": passage.page_end,
        "text": passage.text,
        "source_url": passage.source_url,
        "citation_label": citation_label(passage),
    }


def passage_hit(passage: RetrievedPassage) -> PassageHit:
    return PassageHit(**passage_fields(passage), score=passage.score)


def citation(valid: ValidCitation) -> Citation:
    passage = valid.passage
    return Citation(
        number=valid.number,
        passage_id=passage.id,
        corpus=CorpusId(passage.corpus),
        document_id=passage.document_id,
        document_title=passage.document_title,
        section_id=passage.section_id,
        heading=passage.heading,
        page_start=passage.page_start,
        page_end=passage.page_end,
        quote=valid.quote,
        source_url=passage.source_url,
        citation_label=citation_label(passage),
    )


def question_out(question: Question) -> QuestionOut:
    return QuestionOut.model_validate(question)

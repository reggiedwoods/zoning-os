"""Builds web/src/mocks/fixtures.json from the ingested database, for mock mode.

Run in the api container: python /scripts/export_fixtures.py /web-mocks/fixtures.json
With --check, only validates an existing file against the excerpt limits (SI-25).
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import get_settings
from app.corpora import CorpusId
from app.rag.embedder import build_embedder
from app.repositories.base import PageRequest
from app.repositories.users import UserRepository
from app.schemas.users import UserOut
from app.services.corpora import CatalogService
from app.services.presenters import passage_hit
from app.services.retrieval import RetrievalService

MAX_PER_CORPUS = 5
MAX_CHARS = 400
SAMPLE_QUESTIONS = {
    CorpusId.IRC_2021: "minimum ceiling height habitable rooms",
    CorpusId.IBC_2021: "occupant load areas without fixed seating",
    CorpusId.MA_225CMR22: "stretch energy code requirements",
    CorpusId.BOSTON_ZONING: "appeal to the board of appeal",
}


def _clip(text: str) -> str:
    return text if len(text) <= MAX_CHARS else text[: MAX_CHARS - 1].rstrip() + "…"


async def _export() -> dict[str, Any]:
    settings = get_settings()
    engine = create_async_engine(settings.database_url, hide_parameters=True)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    embedder = build_embedder(settings)
    data: dict[str, Any] = {"passages": [], "pages": [], "documents": []}
    async with factory() as session:
        catalog = CatalogService(session)
        data["users"] = [
            UserOut.model_validate(user).model_dump(mode="json")
            for user in await UserRepository(session).list()
        ]
        data["corpora"] = [corpus.model_dump(mode="json") for corpus in await catalog.corpora()]
        retrieval = RetrievalService(session, embedder, settings.min_vector_similarity)
        for corpus, question in SAMPLE_QUESTIONS.items():
            documents = await catalog.documents(corpus, PageRequest())
            data["documents"] += [doc.model_dump(mode="json") for doc in documents.items[:1]]
            found = await retrieval.search(question, [corpus], MAX_PER_CORPUS)
            for passage in found.passages:
                hit = passage_hit(passage).model_dump(mode="json")
                hit["text"] = _clip(hit["text"])
                data["passages"].append(hit)
                page = await catalog.page(str(passage.document_id), passage.page_start)
                page_json = page.model_dump(mode="json")
                page_json["text"] = _clip(page_json["text"])
                if page_json not in data["pages"]:
                    data["pages"].append(page_json)
        data["ingestion_runs"] = [
            run.model_dump(mode="json") for run in await catalog.ingestion_runs()
        ]
    await engine.dispose()
    return data


def check(data: dict[str, Any]) -> list[str]:
    problems = []
    for key in ("users", "corpora", "documents", "pages", "passages", "ingestion_runs"):
        if key not in data:
            problems.append(f"missing key: {key}")
    counts: dict[str, int] = {}
    for passage in data.get("passages", []):
        counts[passage["corpus"]] = counts.get(passage["corpus"], 0) + 1
        if len(passage["text"]) > MAX_CHARS:
            problems.append(f"passage over {MAX_CHARS} characters: {passage['id']}")
    problems += [f"more than {MAX_PER_CORPUS} passages: {c}" for c, n in counts.items() if n > MAX_PER_CORPUS]
    problems += [
        f"page over {MAX_CHARS} characters: {page['document_id']}/{page['page_number']}"
        for page in data.get("pages", [])
        if len(page["text"]) > MAX_CHARS
    ]
    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        data = json.loads(args.output.read_text())
    else:
        data = asyncio.run(_export())
        args.output.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    problems = check(data)
    for problem in problems:
        sys.stderr.write(problem + "\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

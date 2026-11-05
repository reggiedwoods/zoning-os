"""Reciprocal Rank Fusion. Retrieval runs it in SQL; this copy documents and tests it."""

from collections.abc import Hashable, Sequence

RRF_K = 60
CANDIDATES = 40


def rrf_scores[T: Hashable](ranked_lists: Sequence[Sequence[T]]) -> dict[T, float]:
    scores: dict[T, float] = {}
    for ranked in ranked_lists:
        for rank, item in enumerate(ranked, start=1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (RRF_K + rank)
    return scores


def fuse[T: Hashable](ranked_lists: Sequence[Sequence[T]], limit: int) -> list[T]:
    scores = rrf_scores(ranked_lists)
    return sorted(scores, key=lambda item: scores[item], reverse=True)[:limit]

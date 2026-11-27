from __future__ import annotations

from collections.abc import Sequence

from lexical import BM25, Document, Hit
from semantic import DenseSearch, Encoder


def rrf(rankings: Sequence[Sequence[Hit]], constant: int = 60) -> list[Hit]:
    if constant < 1:
        raise ValueError("RRF constant must be positive")
    scores: dict[str, float] = {}
    for ranking in rankings:
        if len({hit.id for hit in ranking}) != len(ranking):
            raise ValueError("each ranking must contain unique document IDs")
        for rank, hit in enumerate(ranking, 1):
            scores[hit.id] = scores.get(hit.id, 0) + 1 / (constant + rank)
    return sorted(
        (Hit(doc_id, score) for doc_id, score in scores.items()),
        key=lambda hit: (-hit.score, hit.id),
    )


class HybridSearch:
    def __init__(self, documents: list[Document], encoder: Encoder, depth: int = 20) -> None:
        if depth < 1:
            raise ValueError("candidate depth must be positive")
        self.lexical, self.dense = BM25(documents), DenseSearch(documents, encoder)
        self.depth = depth

    def search(self, query: str, k: int = 5) -> tuple[list[Hit], dict[str, list[str]]]:
        if k < 1:
            raise ValueError("k must be positive")
        if k > self.depth:
            raise ValueError("k cannot exceed candidate depth")
        lexical = self.lexical.search(query, self.depth)
        dense = self.dense.search(query, self.depth)
        return rrf([lexical, dense])[:k], {
            "lexical": [hit.id for hit in lexical],
            "dense": [hit.id for hit in dense],
        }

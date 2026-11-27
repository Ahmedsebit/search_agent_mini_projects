from __future__ import annotations

import json
import math
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from lexical import BM25, Document, Hit

MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"


class Scorer(Protocol):
    name: str

    def score(self, query: str, documents: Sequence[Document]) -> list[float]: ...


class ModelScorer:
    def __init__(self, model: str = MODEL) -> None:
        from sentence_transformers import CrossEncoder

        self.name = model
        self.model = CrossEncoder(model, device="cpu", max_length=512)

    def score(self, query: str, documents: Sequence[Document]) -> list[float]:
        values = self.model.predict(
            [(query, doc.content) for doc in documents],
            batch_size=16,
            show_progress_bar=False,
        )
        return [float(value) for value in values]


class FixtureScorer:
    name = "OFFLINE FIXTURE - prerecorded scores, not a cross-encoder"

    def __init__(self) -> None:
        self.scores = json.loads(
            Path(__file__).with_name("scores.json").read_text(encoding="utf-8")
        )

    def score(self, query: str, documents: Sequence[Document]) -> list[float]:
        if query not in self.scores or any(d.id not in self.scores[query] for d in documents):
            raise ValueError(
                "fixture has no scores for this request; use the default query or model"
            )
        return [float(self.scores[query][doc.id]) for doc in documents]


class RerankedSearch:
    def __init__(self, documents: list[Document], scorer: Scorer, depth: int = 3) -> None:
        if depth < 1:
            raise ValueError("rerank depth must be positive")
        self.index, self.documents = BM25(documents), {d.id: d for d in documents}
        self.scorer, self.depth = scorer, depth

    def search(self, query: str, k: int = 5) -> tuple[list[Hit], list[str], dict[str, float]]:
        if k < 1:
            raise ValueError("k must be positive")
        candidates = self.index.search(query, max(k, self.depth))
        head, tail = candidates[: self.depth], candidates[self.depth :]
        if not head:
            return [], [], {}
        values = self.scorer.score(query, [self.documents[hit.id] for hit in head])
        if len(values) != len(head) or any(not math.isfinite(value) for value in values):
            raise ValueError("scorer must return one finite score per candidate")
        scores = {hit.id: value for hit, value in zip(head, values, strict=True)}
        ordered = sorted(head, key=lambda hit: (-scores[hit.id], hit.id)) + tail
        return ordered[:k], [hit.id for hit in candidates], scores

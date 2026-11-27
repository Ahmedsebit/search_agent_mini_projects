from __future__ import annotations

import json
import math
from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from lexical import Document, Hit

MODEL = "sentence-transformers/all-MiniLM-L6-v2"


class Encoder(Protocol):
    name: str

    def encode(self, texts: Sequence[str]) -> list[list[float]]: ...


class ModelEncoder:
    def __init__(self, model: str = MODEL) -> None:
        from sentence_transformers import SentenceTransformer

        self.name = model
        self.model = SentenceTransformer(model, device="cpu")
        self.model.max_seq_length = 256

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = self.model.encode(
            list(texts), batch_size=16, show_progress_bar=False, convert_to_numpy=True
        )
        return [[float(value) for value in row] for row in vectors]


class FixtureEncoder:
    name = "OFFLINE FIXTURE - prerecorded vectors, not a semantic model"

    def __init__(self, vectors: dict[str, list[float]]) -> None:
        self.vectors = vectors

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        missing = [text for text in texts if text not in self.vectors]
        if missing:
            raise ValueError("fixture has no vector for this text; use the default query or model")
        return [list(self.vectors[text]) for text in texts]


def fixture_encoder(documents: Sequence[Document]) -> FixtureEncoder:
    data = json.loads(Path(__file__).with_name("vectors.json").read_text(encoding="utf-8"))
    vectors = {d.content: data["documents"][d.id] for d in documents}
    vectors.update(data["queries"])
    return FixtureEncoder(vectors)


def unit_vector(values: Sequence[float]) -> list[float]:
    if not values or any(not math.isfinite(value) for value in values):
        raise ValueError("embeddings must be nonempty and finite")
    norm = math.sqrt(sum(value * value for value in values))
    if not math.isfinite(norm) or norm == 0:
        raise ValueError("embeddings must have a finite, nonzero norm")
    return [value / norm for value in values]


class DenseSearch:
    def __init__(self, documents: Sequence[Document], encoder: Encoder) -> None:
        self.documents, self.encoder = list(documents), encoder
        if len({d.id for d in documents}) != len(documents):
            raise ValueError("document IDs must be unique")
        rows = encoder.encode([d.content for d in documents]) if documents else []
        if len(rows) != len(documents):
            raise ValueError("encoder row count does not match the corpus")
        self.vectors = [unit_vector(row) for row in rows]
        if len({len(row) for row in self.vectors}) > 1:
            raise ValueError("embedding dimensions must agree")

    def search(self, query: str, k: int = 5) -> list[Hit]:
        if k < 1:
            raise ValueError("k must be positive")
        if not query.strip() or not self.documents:
            return []
        encoded = self.encoder.encode([query])
        if len(encoded) != 1:
            raise ValueError("encoder must return exactly one query vector")
        vector = unit_vector(encoded[0])
        if len(vector) != len(self.vectors[0]):
            raise ValueError("query and document embedding dimensions differ")
        hits = [
            Hit(doc.id, sum(a * b for a, b in zip(row, vector, strict=True)))
            for doc, row in zip(self.documents, self.vectors, strict=True)
        ]
        return sorted(hits, key=lambda hit: (-hit.score, hit.id))[:k]

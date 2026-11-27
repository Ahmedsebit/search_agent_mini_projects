from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Document:
    id: str
    title: str
    text: str
    metadata: dict[str, str] = field(default_factory=dict)

    @property
    def content(self) -> str:
        return f"{self.title}\n{self.text}"


@dataclass(frozen=True)
class Hit:
    id: str
    score: float


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def load_documents(path: Path | None = None) -> list[Document]:
    source = path if path is not None else Path(__file__).with_name("data.json")
    rows = json.loads(source.read_text(encoding="utf-8"))
    return [Document(**row) for row in rows]


class BM25:
    def __init__(self, documents: Sequence[Document], k1: float = 1.5, b: float = 0.75) -> None:
        if not math.isfinite(k1) or k1 < 0 or not math.isfinite(b) or not 0 <= b <= 1:
            raise ValueError("k1 must be finite and nonnegative; b must be in [0, 1]")
        self.documents = list(documents)
        if len({d.id for d in self.documents}) != len(self.documents):
            raise ValueError("document IDs must be unique")
        self.k1, self.b = k1, b
        self.frequencies = [Counter(tokenize(d.content)) for d in self.documents]
        self.lengths = [sum(counts.values()) for counts in self.frequencies]
        self.average_length = sum(self.lengths) / len(self.lengths) if self.lengths else 0
        self.df: Counter[str] = Counter()
        self.postings: dict[str, set[int]] = defaultdict(set)
        for index, counts in enumerate(self.frequencies):
            self.df.update(counts.keys())
            for term in counts:
                self.postings[term].add(index)

    def search(self, query: str, k: int = 5) -> list[Hit]:
        if k < 1:
            raise ValueError("k must be positive")
        terms = sorted(set(tokenize(query)))
        candidates = set().union(*(self.postings.get(t, set()) for t in terms))
        hits = []
        for index in candidates:
            score = 0.0
            for term in terms:
                tf = self.frequencies[index][term]
                if not tf:
                    continue
                count, df = len(self.documents), self.df[term]
                idf = math.log1p((count - df + 0.5) / (df + 0.5))
                length = 1 - self.b + self.b * self.lengths[index] / self.average_length
                score += idf * tf * (self.k1 + 1) / (tf + self.k1 * length)
            if score > 0:
                hits.append(Hit(self.documents[index].id, score))
        return sorted(hits, key=lambda hit: (-hit.score, hit.id))[:k]

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from lexical import Document, tokenize

STOP = {
    "a",
    "an",
    "the",
    "is",
    "are",
    "to",
    "of",
    "for",
    "and",
    "or",
    "how",
    "do",
    "i",
    "my",
    "your",
    "can",
    "please",
    "latest",
    "newest",
    "most",
    "recent",
}
PRODUCT = re.compile(r"\bproduct:([a-z0-9_-]+)\b", re.IGNORECASE)
RECENT = re.compile(r"\b(latest|newest|most recent)\b", re.IGNORECASE)


@dataclass(frozen=True)
class Sentence:
    text: str
    citations: tuple[str, ...]


@dataclass(frozen=True)
class Answer:
    sentences: tuple[Sentence, ...]

    @property
    def text(self) -> str:
        return " ".join(
            sentence.text + " " + "".join(f"[{doc_id}]" for doc_id in sentence.citations)
            for sentence in self.sentences
        ).strip()


def words(text: str) -> set[str]:
    return {word for word in tokenize(text) if word not in STOP}


def intent(query: str) -> tuple[set[str], str | None]:
    match = PRODUCT.search(query)
    if "product:" in query.lower() and match is None:
        raise ValueError("product filter must have a nonempty identifier")
    return words(PRODUCT.sub("", query)), match.group(1).lower() if match else None


def updated(doc: Document) -> date:
    return date.fromisoformat(doc.metadata["updated_at"])


class ExtractiveAnswerer:
    def answer(self, query: str, retrieved: Sequence[Document], limit: int = 3) -> Answer:
        if limit < 1:
            raise ValueError("sentence limit must be positive")
        topic, product = intent(query)
        candidates = []
        for rank, doc in enumerate(retrieved):
            if product and doc.metadata["product"].lower() != product:
                continue
            sentences = [
                sentence.strip()
                for sentence in re.split(r"(?<=[.!?])\s+|\n+", doc.text)
                if sentence.strip()
            ]
            if not sentences:
                continue
            best = max(sentences, key=lambda sentence: len(topic & words(sentence)))
            overlap = len(topic & words(best))
            if overlap:
                recency = -updated(doc).toordinal() if RECENT.search(query) else 0
                candidates.append((-overlap, recency, rank, doc.id, best))
        candidates.sort()
        return Answer(
            tuple(Sentence(text, (doc_id,)) for _, _, _, doc_id, text in candidates[:limit])
        )

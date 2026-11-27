from __future__ import annotations

import math
import re
from datetime import datetime

from lexical import BM25, Document, Hit, tokenize

RECENT = re.compile(r"\b(latest|newest|recent)\b", re.IGNORECASE)
FROM = re.compile(r"\bfrom\s+(.+?)\s*$", re.IGNORECASE)
STRUCTURAL = {"email", "emails", "message", "messages", "from", "latest", "newest", "recent"}


class HandoffSearch:
    def __init__(self, documents: list[Document], half_life_days: float = 30) -> None:
        if not math.isfinite(half_life_days) or half_life_days <= 0:
            raise ValueError("half life must be finite and positive")
        self.documents, self.half_life_days = documents, half_life_days
        self.times = {d.id: datetime.fromisoformat(d.metadata["sent_at"]) for d in documents}
        if any(time.tzinfo is None for time in self.times.values()):
            raise ValueError("timestamps must include a timezone")
        self.reference = max(self.times.values()) if self.times else None
        self.flat = BM25(
            [Document(d.id, d.title, f"{d.metadata['sender']} {d.text}") for d in documents]
        )
        self.fields = {
            field: BM25(
                [
                    Document(
                        d.id, "", d.metadata["sender"] if field == "sender" else getattr(d, field)
                    )
                    for d in documents
                ]
            )
            for field in ("title", "text", "sender")
        }

    def search(
        self, query: str, k: int = 5, *, field_aware: bool = False, temporal: bool = False
    ) -> list[Hit]:
        if k < 1:
            raise ValueError("k must be positive")
        if field_aware:
            sender = FROM.search(query)
            content = query[: sender.start()] if sender else query
            topic = " ".join(t for t in tokenize(content) if t not in STRUCTURAL)
            scores: dict[str, float] = {}
            for field, weight in (("title", 2.0), ("text", 1.0), ("sender", 1.0)):
                for hit in self.fields[field].search(topic, max(1, len(self.documents))):
                    scores[hit.id] = scores.get(hit.id, 0) + weight * hit.score
            if sender:
                for hit in self.fields["sender"].search(
                    sender.group(1), max(1, len(self.documents))
                ):
                    scores[hit.id] = scores.get(hit.id, 0) + 4.0 * hit.score
            hits = [Hit(doc_id, score) for doc_id, score in scores.items()]
        else:
            hits = self.flat.search(query, max(1, len(self.documents)))
        if temporal and RECENT.search(query) and self.reference is not None:
            adjusted = []
            for hit in hits:
                age = (self.reference - self.times[hit.id]).total_seconds() / 86400
                factor = 0.7 + 0.3 * math.exp(-math.log(2) * age / self.half_life_days)
                adjusted.append(Hit(hit.id, hit.score * factor))
            hits = adjusted
        return sorted(hits, key=lambda hit: (-hit.score, hit.id))[:k]

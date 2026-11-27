from __future__ import annotations

import math
from collections.abc import Mapping, Sequence


def evaluate(ranked: Sequence[str], relevance: Mapping[str, int], k: int = 3) -> dict[str, float]:
    if k < 1:
        raise ValueError("k must be positive")
    if len(set(ranked)) != len(ranked):
        raise ValueError("ranked IDs must be unique")
    if any(grade < 0 for grade in relevance.values()):
        raise ValueError("relevance grades must be nonnegative")
    relevant = {doc_id for doc_id, grade in relevance.items() if grade > 0}
    top = list(ranked[:k])
    found = len(set(top) & relevant)

    def dcg(grades: Sequence[int]) -> float:
        return sum((2**grade - 1) / math.log2(rank + 2) for rank, grade in enumerate(grades))

    ideal = dcg(sorted(relevance.values(), reverse=True)[:k])
    return {
        "precision": found / k,
        "recall": found / len(relevant) if relevant else 0.0,
        "mrr": next((1 / rank for rank, doc_id in enumerate(ranked, 1) if doc_id in relevant), 0.0),
        "ndcg": dcg([relevance.get(doc_id, 0) for doc_id in top]) / ideal if ideal else 0.0,
    }

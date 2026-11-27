from __future__ import annotations

from collections.abc import Sequence

from lexical import Document


def silver_benchmark(documents: Sequence[Document]) -> list[dict[str, object]]:
    services = sorted({d.metadata["service"] for d in documents})
    return [
        {
            "query": f"service:{service}",
            "relevant": sorted(d.id for d in documents if d.metadata["service"] == service),
            "label_source": "silver: exact service metadata",
        }
        for service in services
    ]


def audit_labels(human: Sequence[int], silver: Sequence[int]) -> dict[str, float | int | None]:
    if len(human) != len(silver) or any(x not in {0, 1} for x in [*human, *silver]):
        raise ValueError("human and silver must be equal-length binary labels")
    n = len(human)
    if not n:
        raise ValueError("label at least one pair")
    observed = sum(a == b for a, b in zip(human, silver, strict=True)) / n
    ph, ps = sum(human) / n, sum(silver) / n
    expected = ph * ps + (1 - ph) * (1 - ps)
    kappa = (observed - expected) / (1 - expected) if expected < 1 else None
    positives = sum(silver)
    precision = (
        sum(a for a, b in zip(human, silver, strict=True) if b) / positives if positives else None
    )
    return {"n": n, "kappa": kappa, "silver_precision": precision}

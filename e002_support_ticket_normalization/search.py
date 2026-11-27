from __future__ import annotations

import re
from dataclasses import dataclass

from lexical import BM25, Document, Hit, tokenize

ALIASES = {"auth": ("authentication",), "svc": ("service",), "sam": ("samuel", "price")}
MISSPELLINGS = {"pasword": "password", "autentication": "authentication"}
KNOWN_NAMES = (("sam", "reed"), ("samuel", "price"))


@dataclass(frozen=True)
class Normalization:
    query: str
    additions: tuple[str, ...]
    suppressed: tuple[str, ...]


def normalize(query: str, protect_names: bool = True) -> Normalization:
    text = re.sub(r"\btime-out\b", "timeout", query, flags=re.IGNORECASE)
    tokens = tokenize(text)
    protected: set[int] = set()
    if protect_names:
        for name in sorted(KNOWN_NAMES, key=lambda words: -len(words)):
            for start in range(len(tokens) - len(name) + 1):
                if tuple(tokens[start : start + len(name)]) == name:
                    protected.update(range(start, start + len(name)))
    additions, suppressed = [], []
    for position, token in enumerate(tokens):
        if token in MISSPELLINGS:
            additions.append(MISSPELLINGS[token])
        if token in ALIASES:
            if position in protected:
                suppressed.append(token)
            else:
                additions.extend(ALIASES[token])
    unique = tuple(dict.fromkeys(additions))
    return Normalization(" ".join(dict.fromkeys(tokens + additions)), unique, tuple(suppressed))


class TicketSearch:
    def __init__(self, documents: list[Document]) -> None:
        self.index = BM25(documents)

    def search(
        self, query: str, mode: str = "e002b", k: int = 5
    ) -> tuple[list[Hit], Normalization]:
        if mode not in {"baseline", "e002", "e002b"}:
            raise ValueError(f"unknown normalization mode: {mode}")
        plan = (
            Normalization(query, (), ())
            if mode == "baseline"
            else normalize(query, protect_names=mode == "e002b")
        )
        return self.index.search(plan.query, k), plan

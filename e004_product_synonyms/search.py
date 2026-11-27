from __future__ import annotations

import re

from lexical import BM25, Document, Hit

LEXICON = {
    "portable computer": "laptop",
    "notebook": "laptop",
    "wireless buds": "earbuds",
    "running shoes": "trainers",
}


def expand(query: str) -> tuple[str, list[tuple[str, str]]]:
    pairs = list(LEXICON.items()) + [(value, key) for key, value in LEXICON.items()]
    occupied: set[int] = set()
    matches = []
    for source, target in sorted(pairs, key=lambda pair: (-len(pair[0]), pair)):
        pattern = r"(?<![a-z0-9])" + re.escape(source) + r"(?![a-z0-9])"
        for match in re.finditer(pattern, query, re.IGNORECASE):
            span = set(range(match.start(), match.end()))
            if occupied & span:
                continue
            occupied |= span
            matches.append((source, target))
    additions = list(dict.fromkeys(target for _, target in matches))
    return " ".join([query] + additions), matches


class ProductSearch:
    def __init__(self, documents: list[Document]) -> None:
        self.index = BM25(documents)

    def search(self, query: str, enabled: bool = True, k: int = 5) -> tuple[list[Hit], str]:
        rewritten = expand(query)[0] if enabled else query
        return self.index.search(rewritten, k), rewritten

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from datetime import date

from lexical import BM25, Document, Hit, tokenize


@dataclass(frozen=True)
class QueryPlan:
    text: str
    service: str | None = None
    title: str | None = None
    since: date | None = None
    before: date | None = None


def parse_date(value: str) -> date:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("dates must use YYYY-MM-DD")
    return date.fromisoformat(value)


def parse(query: str) -> QueryPlan:
    fields: dict[str, str] = {}
    content = []
    for token in shlex.split(query):
        if ":" not in token:
            content.append(token)
            continue
        name, value = token.split(":", 1)
        if name not in {"service", "title", "since", "before"} or not value:
            raise ValueError(f"unknown or empty filter: {token}")
        if name in fields:
            raise ValueError(f"repeated filter: {name}")
        fields[name] = value.lower()
    since = parse_date(fields["since"]) if "since" in fields else None
    before = parse_date(fields["before"]) if "before" in fields else None
    if since and before and since >= before:
        raise ValueError("since must precede before")
    return QueryPlan(" ".join(content), fields.get("service"), fields.get("title"), since, before)


class IncidentSearch:
    def __init__(self, documents: list[Document]) -> None:
        self.documents = {d.id: d for d in documents}
        self.index = BM25(documents)
        self.dates = {d.id: parse_date(d.metadata["date"]) for d in documents}

    def matches(self, doc: Document, plan: QueryPlan) -> bool:
        return (
            (plan.service is None or doc.metadata["service"].lower() == plan.service)
            and (plan.title is None or set(tokenize(plan.title)) <= set(tokenize(doc.title)))
            and (plan.since is None or self.dates[doc.id] >= plan.since)
            and (plan.before is None or self.dates[doc.id] < plan.before)
        )

    def search(self, query: str, k: int = 5) -> list[Hit]:
        if k < 1:
            raise ValueError("k must be positive")
        plan = parse(query)
        candidates = (
            self.index.search(plan.text, max(1, len(self.documents)))
            if tokenize(plan.text)
            else [Hit(doc_id, 0.0) for doc_id in sorted(self.documents)]
        )
        return [hit for hit in candidates if self.matches(self.documents[hit.id], plan)][:k]

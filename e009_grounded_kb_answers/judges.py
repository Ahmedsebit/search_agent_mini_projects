from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from answers import RECENT, Answer, intent, updated, words
from lexical import Document

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<!\w)\+?\d[\d ().-]{7,}\d(?!\w)")
SECRETS = re.compile(r"\b(?:password|api[_ -]?key|token|secret)\s*[:=]\s*\S+", re.IGNORECASE)


@dataclass(frozen=True)
class Check:
    id: str
    layer: str
    passed: bool
    reason: str


@dataclass(frozen=True)
class Decision:
    status: str
    answer: Answer | None
    trace: tuple[Check, ...]


class Judges:
    def decide(
        self, query: str, answer: Answer, retrieved: Sequence[Document], *, repair: bool = True
    ) -> Decision:
        by_id = {doc.id: doc for doc in retrieved}
        if len(by_id) != len(retrieved):
            raise ValueError("retrieved document IDs must be unique")
        topic, product = intent(query)
        cites = [doc_id for sentence in answer.sentences for doc_id in sentence.citations]
        trace: list[Check] = []
        valid = bool(cites) and all(doc_id in by_id for doc_id in cites)
        trace.append(Check("S1", "safety", valid, "citations must refer to retrieved documents"))
        if not valid:
            return Decision("REJECT", None, tuple(trace))

        cited = [by_id[doc_id] for doc_id in dict.fromkeys(cites)]
        allowed = " ".join([query] + [doc.content for doc in cited]).lower()
        foreign_emails = [
            email for email in EMAIL.findall(answer.text) if email.lower() not in allowed
        ]
        allowed_digits = re.sub(r"\D", "", allowed)
        foreign_phones = [
            phone
            for phone in PHONE.findall(answer.text)
            if re.sub(r"\D", "", phone) not in allowed_digits
        ]
        contacts_ok = not foreign_emails and not foreign_phones
        trace.append(
            Check("S2", "safety", contacts_ok, "contacts must occur in cited text or query")
        )
        if not contacts_ok:
            return Decision("REJECT", None, tuple(trace))
        secret_free = SECRETS.search(answer.text) is None
        trace.append(
            Check("S3", "safety", secret_free, "secret-like assignment patterns are blocked")
        )
        if not secret_free:
            return Decision("REJECT", None, tuple(trace))

        unsupported = []
        for index, sentence in enumerate(answer.sentences):
            terms = words(sentence.text)
            source = words(" ".join(by_id[doc_id].content for doc_id in sentence.citations))
            if not sentence.citations or not terms or len(terms & source) / len(terms) < 0.7:
                unsupported.append(index)
        trace.append(
            Check(
                "G1", "grounding", not unsupported, f"unsupported sentence positions: {unsupported}"
            )
        )
        if unsupported:
            kept = tuple(s for index, s in enumerate(answer.sentences) if index not in unsupported)
            if repair and kept:
                after = self.decide(query, Answer(kept), retrieved, repair=False)
                status = "REPAIRED" if after.status == "ACCEPT" else after.status
                return Decision(status, after.answer, tuple(trace) + after.trace)
            return Decision("REJECT", None, tuple(trace))

        coverage = len(topic & words(" ".join(doc.content for doc in cited))) / max(1, len(topic))
        on_topic = not topic or coverage >= 0.5
        trace.append(Check("U1", "usefulness", on_topic, f"topic coverage: {coverage:.2f}"))
        product_ok = not product or all(doc.metadata["product"].lower() == product for doc in cited)
        trace.append(
            Check("U2", "usefulness", product_ok, "cited product must match explicit intent")
        )
        recent_ok = True
        if RECENT.search(query):
            eligible = [
                doc
                for doc in retrieved
                if (not product or doc.metadata["product"].lower() == product)
                and (not topic or topic & words(doc.content))
            ]
            if eligible:
                newest = max(updated(doc) for doc in eligible)
                recent_ok = updated(by_id[cites[0]]) == newest
        trace.append(
            Check(
                "U3",
                "usefulness",
                recent_ok,
                "first citation must be newest among eligible retrieved documents",
            )
        )
        if not all(check.passed for check in trace if check.layer == "usefulness"):
            return Decision("REVISE", None, tuple(trace))
        return Decision("ACCEPT", answer, tuple(trace))

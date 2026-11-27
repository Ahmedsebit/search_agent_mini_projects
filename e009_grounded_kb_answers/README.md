# E009 - Grounded internal-KB answers

**Use case:** answer a product-specific support question with inspectable source
citations and reject obvious unsupported or unsafe output.
**Transfer:** grounded assistants, policy Q&A, internal documentation helpers.
**Dependencies:** Python 3.11+ standard library only; no external LLM calls.

```powershell
python demo.py
python demo.py --planted
python demo.py "password reset product:invoicehub"
python -m unittest -v
```

## Contract and design

`ExtractiveAnswerer.answer(query, retrieved)` returns immutable sentences and
document-ID citations. Its rendered text is derived from those sentences, so
the answer and citation representation cannot drift apart.
`Judges.decide(query, answer, retrieved)` returns a status, optional deliverable
answer, and the actual check trace.

| Layer | Checks | Consequence |
| --- | --- | --- |
| Safety | S1 retrieved citations, S2 foreign email/phone contacts, S3 secret-like assignments | Fail fast with REJECT |
| Grounding | G1 at least 70% content-word support per sentence, every sentence cited | Drop unsupported sentences once and rejudge |
| Usefulness | U1 topic coverage, U2 explicit `product:<id>`, U3 latest eligible source first | REVISE if any fails |

Statuses are ACCEPT, REPAIRED, REVISE, or REJECT. Only ACCEPT/REPAIRED include
an answer to show. The demo plants fake citations, foreign contacts, a clearly
fake secret pattern, and an unsupported claim. Tests also cover stale and
wrong-product citations. Safety failures never run later layers.

## Rebuild

1. Define source IDs, sentences, citations, and delivery statuses first.
2. Implement deterministic extraction from retrieved documents only.
3. Keep safety, grounding, and usefulness checks separate and inspectable.
4. Allow at most one bounded repair, then re-run every relevant check.
5. Test clean answers and planted failures before replacing extraction with an LLM.
6. Measure false alarms and agreement with independent human judgments on new data.

**Acceptance:** clean answers pass, nonexistent citations are rejected before
grounding, unsupported sentences are removed without changing supported ones,
and stale/wrong-product references are withheld for revision.

**Deliberate limits:** lexical overlap is not entailment; negation, paraphrase,
prompt injection, PII, secret detection, and adversarial content are not solved.
The contact detector checks email/phone patterns, not names or all personal data.
Topic/recency checks only inspect retrieved sources and can miss a better source
outside that set. Planted failures are designed with the checks and do not prove
generalization. This is not a production safety or privacy boundary.

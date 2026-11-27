# E003 - Project handoff email search

**Use case:** find the latest Atlas handoff from a specific person without
mistaking a name mentioned in the body for the sender.
**Transfer:** news fields, activity feeds, author/date-sensitive document search.
**Dependencies:** Python 3.11+ standard library only.

```powershell
python demo.py --arm control
python demo.py --arm field
python demo.py --arm temporal
python demo.py --arm combined
python -m unittest -v
```

## Contract and design

`HandoffSearch.search(query, k, field_aware=False, temporal=False)` exposes
independent treatment switches. Field search weights title, body, and sender;
an explicit trailing `from <name>` routes that span to sender only.
This project uses a weighted sum of per-field BM25 scores, **not an exact
reproduction of the original lab's BM25F implementation**.

Recency activates only for `latest`, `newest`, or `recent`. It multiplies the
lexical score by `0.7 + 0.3 * exp(-log(2) * age_days / half_life_days)`.
The reference time is the corpus maximum, never today's wall clock. Non-temporal
queries preserve their rankings and scores exactly.

## Rebuild

1. Establish flat-field BM25 as the control.
2. Route a sender span separately from content terms.
3. Implement fixed-reference recency without modifying the lexical index.
4. Run all four arms; inspect field-only, temporal-only, and mixed queries.
5. Move the idea to news: author, headline, body, published_at.

**Acceptance:** explicit sender intent favors actual senders, newer otherwise
identical emails outrank older ones, and queries without time cues are invariant.

**Deliberate limits:** trailing sender syntax only, timezone-aware complete
timestamps, fixed weights, no hard sender filter, and no earliest/oldest support.
Field and recency weights are illustrative, not tuned or validated parameters.

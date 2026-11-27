# E005 - Structured incident search

**Use case:** find payment latency incidents within a precise date window.
**Transfer:** audit logs, issue trackers, medical records with explicit metadata.
**Dependencies:** Python 3.11+ standard library only.

```powershell
python demo.py
python demo.py 'service:payments title:"invoice outage"'
python demo.py --benchmark
python -m unittest -v
```

## Contract and design

`parse(query)` creates a `QueryPlan`. Supported syntax:

| Operator | Meaning |
| --- | --- |
| `service:payments` | Exact service metadata, case-insensitive |
| `title:"invoice outage"` | Every title term must appear in the title |
| `since:2026-03-01` | Inclusive start date |
| `before:2026-04-01` | Exclusive end date |

Remaining words are searched with unchanged BM25. Apply filters before final
top-K truncation so an excluded high scorer cannot hide valid lower candidates.
A filters-only query deliberately lists matches with score 0, ID-sorted.
Unknown, empty, repeated, malformed, or inverted filters raise errors.

`silver_benchmark` derives service queries from metadata and marks their labels
as silver. `audit_labels(human, silver)` reports binary Cohen's kappa and silver
precision. Create a blind labeling sheet before comparing these arrays; generated
metadata labels are not independent human relevance judgments. Constant-label
degeneracy reports kappa as unavailable rather than an adoption decision.

## Rebuild

1. Parse operators separately from the free-text query.
2. Test service isolation, title routing, and both date boundaries.
3. Keep filter-only semantics explicit.
4. Build a deterministic metadata-derived benchmark.
5. Blindly label a sample and inspect agreement before trusting its metrics.

**Acceptance:** service/title/date constraints all hold, April 1 is excluded
from the March window, and invalid filters never degrade into unconstrained search.

**Deliberate limits:** dates rather than timezones, one value per operator,
small in-memory candidate pool, and only one sample silver scenario. The
human-label workflow is an API example, not the lab's full U3 auditing pipeline.

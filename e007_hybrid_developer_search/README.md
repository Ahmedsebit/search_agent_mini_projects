# E007 - Hybrid developer-document search

**Use case:** combine exact identifiers such as HTTP 429 with descriptions such
as sending too much traffic. **Transfer:** API docs, code knowledge bases, catalogs.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe demo.py
python demo.py --backend fixture
python -m unittest -v
```

## Contract and design

`HybridSearch(documents, encoder, depth).search(query, k)` returns fused hits
and both source rankings. `rrf` assigns `sum(1 / (60 + rank))` across source
lists, takes their union, and breaks ties by ID. It never adds raw BM25 and
cosine scores, whose scales are unrelated.

`lexical.py` and `semantic.py` are local standalone snapshots, not imports from
E001 or E006. The real CPU embedding model and explicit fixture limitations are
the same techniques, but this project has its own developer-document data.
Candidate depth bounds recall; K cannot exceed it.

## Rebuild

1. Implement and hand-check fusion on two short rankings.
2. Add independent lexical and dense retrieval.
3. Preserve source ranks for explanations and debugging.
4. Compare lexical, dense-only, and hybrid on the same judged queries.
5. Transfer to code search with symbol names and natural-language questions.

**Acceptance:** a document supported by both lists can outrank either list's
single-source candidate; scores do not affect RRF except through rank;
duplicates inside a source list are rejected.

**Deliberate limits:** fixed equal source weights, fixed RRF constant, small
in-memory corpus, no permission filtering or learned fusion. Offline fixtures
do not establish semantic quality. The real model downloads on first use.

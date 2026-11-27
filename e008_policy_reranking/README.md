# E008 - Policy candidate reranking

**Use case:** distinguish an overseas conference hotel policy from keyword
matches about domestic hotels, online conferences, or receipts.
**Transfer:** policy, legal, compliance, and specialized passage search.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe demo.py
python demo.py --backend fixture
python -m unittest -v
```

## Contract and design

`Scorer.score(query, documents)` produces one finite score per candidate.
The real CPU scorer jointly encodes each query/document pair using
`cross-encoder/ms-marco-MiniLM-L-6-v2`.
`RerankedSearch.search` returns ordered hits, original candidates, and separate
model scores. `Hit.score` remains the original lexical score; after reranking
the output is intentionally not sorted by that number.

Only the first `depth` candidates are reordered; the tail stays in lexical order.
The full candidate set is preserved before final K truncation. At a smaller K,
top-K recall can change. A reranker cannot recover an absent document.
Model logits are ranking scores, not calibrated relevance probabilities.

## Rebuild

1. Build lexical candidate retrieval and freeze its behavior.
2. Define a pair-scoring interface with strict output validation.
3. Reorder only the allowed head and preserve the tail.
4. Compare ranking quality and measured latency at several preregistered depths.
5. Transfer to another policy set and include near-miss negative examples.

**Acceptance:** all candidates remain available, the unscored tail is unchanged,
and malformed scorer output raises an error. The fixture proves these
invariants, not real-model quality. Full model runs download weights initially.

**Deliberate limits:** short passages, fixed BM25 candidates, no chunking,
512-token pair limit, and no caching or model serving. Verify latency on your
target machine before treating an ordering improvement as worth the cost.

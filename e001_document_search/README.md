# E001 - Engineering document search

**Use case:** find a runbook or policy from a short keyword query.
**Transfer:** file search, help centers, issue descriptions.
**Dependencies:** Python 3.11+ standard library only.

```powershell
python demo.py "cache latency"
python demo.py --evaluate
python -m unittest -v
```

## Contract and design

`BM25(documents).search(query, k=5)` returns `Hit(id, score)` values ordered
by score descending, then ID ascending. Documents have `id`, `title`, `text`,
and optional string metadata. Only title/text are indexed. IDs must be unique.
Empty or unknown queries have no hits; invalid parameters raise `ValueError`.

`lexical.py` implements tokenization, term frequencies, document frequencies,
postings, average length, and positive-IDF BM25 with k1=1.5 and b=0.75.
Repeated query terms count once. `metrics.py` computes Precision@K, Recall@K,
untruncated MRR, and exponential-gain NDCG@K. Precision divides by K even if
fewer results exist.

## Rebuild

1. Write `tokenize`, then index counters, lengths, and postings.
2. Implement one-term IDF and saturated, length-normalized TF.
3. Add multi-term scoring and deterministic ties.
4. Implement metrics before inspecting the reference outputs.
5. Replace the corpus and independently judge at least ten new queries.

**Acceptance:** the included tests establish a hand-computable score, stable
ranking, empty input behavior, and metric edge cases. Keep this baseline
unchanged when experimenting with normalization, embeddings, or reranking.

**Deliberate limits:** tiny synthetic corpus, ASCII tokenization, in-memory
index, no stemming, synonyms, access controls, or persistence. The benchmark is
an illustrative example, not statistically meaningful evaluation.

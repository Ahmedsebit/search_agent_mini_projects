# E006 - Semantic help-center search

**Use case:** recover a password article when the user describes lost credentials.
**Transfer:** FAQs, policy search, conceptual document retrieval.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe demo.py
.\.venv\Scripts\python.exe demo.py "How can I change my subscription card?"
python demo.py --backend fixture
python -m unittest -v
```

## Contract and design

`Encoder.encode(texts)` returns one finite nonzero vector per text.
`DenseSearch(documents, encoder).search(query, k)` returns exact cosine-ranked
hits with deterministic ID ties. All vectors are normalized inside the retriever.
Invalid dimensions, row counts, zero vectors, and nonfinite numbers are errors.

The real CPU adapter uses `sentence-transformers/all-MiniLM-L6-v2`, batching
document encoding once at index construction and encoding each query at search.
The first real-model run downloads model weights. `--model` selects an explicit
alternative; results from different models are not directly interchangeable.

The fixture backend only looks up prerecorded vectors for these documents and
the default query. It demonstrates cosine math and wiring, **not learned
semantics**. It intentionally refuses unknown text. Unit tests are offline.

## Rebuild

1. Implement cosine with independently checked small vectors.
2. Define the encoder interface and plug in a deterministic fixture.
3. Add real model batching on CPU behind that interface.
4. Compare with BM25 on canonical, paraphrase, and exact-identifier queries.
5. Substitute a new knowledge domain and judge relevance independently.

**Acceptance:** vector normalization and deterministic sorting pass the offline
tests; the full demo actually executes the local model adapter.
Inspect real results rather than expecting the fixture's ranking to prove quality.

**Deliberate limits:** exact in-memory scan, no vector database or persistence,
256-token model truncation, no chunking, and only synthetic short articles.
For long documents, design chunk IDs and document-level aggregation before reuse.

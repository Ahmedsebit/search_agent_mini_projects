# E004 - Customer vocabulary in product search

**Use case:** a shopper searches for a `portable computer`, but the catalog says
`laptop`. **Transfer:** retail, domain dictionaries, medical or legal terminology.
**Dependencies:** Python 3.11+ standard library only.

```powershell
python demo.py "portable computer" --baseline
python demo.py "portable computer"
python demo.py "paper notebook"
python -m unittest -v
```

## Contract and design

`expand(query)` returns `(rewritten_query, matched_pairs)`.
`ProductSearch.search(query, enabled, k)` returns hits and the actual query used.
The fixed lexicon expands whole phrases in both directions, longest-first,
without overlapping source spans. Original terms remain; additions are deduplicated.
BM25 is unchanged.

## Rebuild

1. Collect real customer vocabulary before judging relevance.
2. Implement a small explicit lexicon with whole-token boundaries.
3. Compare canonical wording with its paraphrase using the same relevant IDs.
4. Add negative/ambiguous cases, particularly `paper notebook`.
5. Apply the interface to another catalog without reusing these exact synonyms.

**Acceptance:** a vocabulary miss becomes retrievable, unrelated queries do
not change, and ambiguity is visible rather than hidden.

**Deliberate limits:** no word-sense disambiguation; `notebook` can expand to
`laptop` even for paper stationery. The example deliberately exposes that
regression. A hand-authored tiny lexicon is not evidence that general synonym
expansion improves search. Do not select synonyms from a held-out test set.

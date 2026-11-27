# E002 / E002b - Messy support-ticket search

**Use case:** users type abbreviations, misspellings, and short names.
**Transfer:** CRM, staff directories, specialized terminology.
**Dependencies:** Python 3.11+ standard library only.

```powershell
python demo.py "auth pasword" --mode baseline
python demo.py "auth pasword" --mode e002
python demo.py "Sam Reed auth" --mode e002
python demo.py "Sam Reed auth" --mode e002b
python -m unittest -v
```

## Contract and design

`TicketSearch.search(query, mode, k)` returns `(hits, normalization)`.
The normalization includes rewritten text, additions, and suppressed aliases.
The baseline BM25 corpus/scoring never changes.

E002 appends configured canonical forms while retaining original query terms.
E002b additionally protects token positions inside known full names before
expanding aliases. For example, expanding `Sam` to `Samuel Price` is unsafe
inside `Sam Reed`, but the unrelated `auth` abbreviation still expands.
Hyphen normalization is a deliberate surface rewrite rather than an alias.

## Rebuild

1. Copy only the data and test contracts into a new project.
2. Implement token-based, whole-word expansions and first-seen deduplication.
3. Add longest-name-first span protection without disabling other expansions.
4. Compare baseline, naive E002, and protected E002b on collision queries.
5. Add your own ambiguous acronym/name and negative examples.

**Acceptance:** recover a lexical miss, suppress only the colliding alias,
avoid substring expansion, and preserve untouched-query rankings.

**Deliberate limits:** tiny hand-authored dictionaries, no spellchecker or
entity recognizer. An ambiguous bare name still expands; this demonstrates
protected full-name spans, not a general identity-resolution solution.

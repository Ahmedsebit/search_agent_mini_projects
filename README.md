# Search and agent mini-projects: E001-E009

Nine independent Python reference projects for learning a technique, rebuilding
it, and transferring it to a different application. E002 includes an E002b
context-aware variant. These are small teaching projects, not reproductions of
the original lab's frozen experiments or evidence of adoption.

| Project | Concrete use case | Main technique | Transfer it to |
| --- | --- | --- | --- |
| [E001](e001_document_search/README.md) | Find engineering documents | BM25 and ranking metrics | Local files, help centers |
| [E002 + E002b](e002_support_ticket_normalization/README.md) | Search messy support tickets | Query normalization and protected name spans | CRM, staff directories |
| [E003](e003_handoff_email_search/README.md) | Find the latest project handoff from a person | Field weighting and explicit recency | News, activity feeds |
| [E004](e004_product_synonyms/README.md) | Find products using customer vocabulary | Controlled synonym expansion | Retail, domain terminology |
| [E005](e005_incident_filters/README.md) | Find incidents by service, title, and date | Structured filters and silver-label checks | Audit logs, issue trackers |
| [E006](e006_semantic_knowledge_search/README.md) | Search a help center by meaning | Local embeddings and exact cosine | FAQs, policies |
| [E007](e007_hybrid_developer_search/README.md) | Find API troubleshooting guides | Lexical/dense reciprocal-rank fusion | Code docs, technical catalogs |
| [E008](e008_policy_reranking/README.md) | Rank the right policy within keyword matches | Cross-encoder candidate reranking | Legal or compliance search |
| [E009](e009_grounded_kb_answers/README.md) | Answer from an internal knowledge base | Extractive answers, citations, layered judges | Grounded assistants |

## Run one project

Python 3.11+ is required. Each folder has its own sample data, implementation,
CLI, and standard-library `unittest` suite. No project imports another folder
or the original research repository.

```powershell
Set-Location C:\src\search_agent_mini_projects\e001_document_search
python demo.py
python -m unittest -v
```

E001-E005 and E009 need no third-party packages. E006-E008 default to real CPU
models. Give each model project its own virtual environment:

```powershell
Set-Location C:\src\search_agent_mini_projects\e006_semantic_knowledge_search
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe demo.py
```

Model downloads occur on the first real-model run and require internet access
and sufficient disk/RAM. Models run locally after download. The real-model
adapters use `sentence-transformers/all-MiniLM-L6-v2` for embeddings and
`cross-encoder/ms-marco-MiniLM-L-6-v2` for reranking. Respect their model licenses.

For E006-E008, `python demo.py --backend fixture` runs an explicitly labelled
offline wiring demo. Its prerecorded vectors/scores are **test doubles, not
semantic models or quality evidence**. Unknown fixture queries fail explicitly;
use the default query or a real model. Unit tests never download models.

## Rebuild rather than copy

1. Run the reference and inspect the tiny dataset.
2. Read the project's contract, tests, and `Rebuild` section.
3. Implement the contract in a new folder without opening the reference code.
4. Bring over the tests, then add a second use case and its own judgments.
5. Compare against a baseline and record regressions, not only improvements.

Each README names what to preserve and what is deliberately simplified.
Small repeated modules such as `lexical.py` and `semantic.py` are intentional
snapshots: a project can be copied elsewhere without sibling dependencies.
Keep separate virtual environments if installing or extending multiple projects.

## Check the entire collection

From this parent folder:

```powershell
python run_checks.py
```

This runs every project's unit tests and offline CLI in a separate process with
that project as its working directory. It does not install dependencies or
download models. Passing these checks establishes wiring and deterministic
behavior, not real-model ranking quality. Use each model project's full demo
and a larger independently judged benchmark for that.

All examples are synthetic. Lexical answer checks are teaching tools, not
production privacy, security, or factuality guarantees.

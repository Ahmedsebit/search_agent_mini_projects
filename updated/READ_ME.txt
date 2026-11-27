REVISED RESEARCH DRAFTS -- 27 NOVEMBER 2026

The seven Word files in this folder are updated copies. The original drafts
one folder above were not modified.

Evidence: artifacts\run-20261127-115610
This contains frozen input snapshots, hashes, exact commands and logs,
per-query outputs, gate reports, model revisions, software versions,
exploratory analyses, and the scripts used to revise the Word files.

RESULTS AND LIMITS

E001, E002 and E002b reproduced their historical rankings and metrics exactly.
All E003 arms passed eligibility but failed adoption guardrails.
E004: engine ADOPT_CANDIDATE; recorded HOLD_COST_UNVERIFIED because this shared
machine does not establish the registered idle-machine timing condition.
E005: NOT_EVALUABLE. No human labels exist, and the generator produced zero
eligible recipient queries; all 30 recipient proposals violated frozen
relevant-set size bounds. Subject/date-range comparisons use unaudited silver.
E006, E007 and E008: NOT_ADOPTED_GUARDRAIL_FAILURE. E008 also exceeded its
observed 600 ms p95 budget, but cost is not its primary verdict.
E009: JUDGES_NOT_VALIDATED. Clean-reference hold-back rate was 30/155 = 0.1935,
above 0.10. All 677 planted failures were caught, a consistency check rather
than independent generalization evidence. Real-answer observations include
146 answers and omit 9 empty retrievals.

The retained retrieval control is E002b. No stage was silently adopted.
V3 finalized only 155 unique gold queries. Five generated silver scenarios
were dropped for incomplete human audits; recipient had no eligible queries.
The proposed expanded, human-validated benchmark is NOT complete.
All timing is observational on this shared machine.

HUMAN WORK STILL REQUIRED

The human_review folder contains fresh copies for grading, separate from the
immutable execution evidence:

v2_label_sheet.csv: 190 pairs (78 subject, 112 date_range).
v3_label_sheet.csv: 134 pairs (38 attachment_file, 48 temporal_newest,
48 temporal_oldest).
Fill human_grade with 0 (not relevant), 1 (partly relevant), or 2 (clearly
relevant), using the query, reference date and displayed synthetic email.

e009_answer_sheet.csv: 40 answers. Fill would_accept with 1 or 0.
Do not inspect automated verdicts or label_key.jsonl before judging.
Private scoring keys and sheet manifests remain in the artifact directory.
Completing labels does not by itself validate a scenario: the registered
agreement, precision and sample-size thresholds must still be evaluated.
Recipient requires a separately registered coverage remedy, not just labels.

u1b_writer_template.csv: 155 source queries with blank variant fields.
This is only a preparation template. U1b remains an unregistered proposal;
independent writers, validation criteria and two-person intent checks must be
frozen before it can supply independent robustness findings.

The optional real LLM-label judge was not run. No provider/model was selected,
no external model received these papers, and no token-saving claim was measured.

CONTINUATION AND REPRODUCTION

Preserve the artifact directory and frozen benchmark files. Score completed
review copies and run any follow-up in a NEW versioned evidence directory.
Do not rerun sheet generators over completed human grades or overwrite the
gold-only v3 freeze when adding validated silver scenarios.

reproduce_papers.py supports --out <new-directory> and explicit stages:
inventory, lexical, e003, benchmarks, e004-e005, e006, e007, e008, v3-e009,
supplement. E007 must not run unless E006 D-A or D-B passes.
The scripts record machine-specific paths; environment versions and the exact
original commands are retained for this execution.

run_e009.py gained --shared for isolated benchmark inputs and now exports the
clean/planted diagnostic rows. Existing retrieval provenance checks remain.
The small source patch and its tests are preserved with the evidence.
Unfinished author, publication-review, independent-study and human-audit items
are explicitly marked PENDING in the Word files rather than invented.

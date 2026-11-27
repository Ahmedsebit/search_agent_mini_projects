from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

from docx import Document

ROOT = Path(r"C:\src\personal_search_agent_lab")
PAPERS = Path(r"C:\Users\ahmedsebit\OneDrive - Microsoft\research_papers")
OUT = PAPERS / "updated" / "artifacts" / "run-20261127-115610"


def read(relative):
    return json.loads((OUT / relative).read_text(encoding="utf-8"))


def main() -> None:
    checks = []
    for name, expected in read("original_paper_hashes.json").items():
        assert hashlib.sha256((PAPERS / name).read_bytes()).hexdigest() == expected, name
    checks.append("All seven original Word files are byte-for-byte unchanged.")
    for name, expected in read("manifest.json")["inputs_sha256"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
    checks.append(
        "Frozen corpus, queries, qrels, annotations and repository control are unchanged."
    )
    commands = [
        json.loads(line)
        for line in (OUT / "commands.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert commands and all(row["exit_code"] == 0 for row in commands)
    checks.append(f"All {len(commands)} recorded experiment commands completed successfully.")
    for path in (OUT / "runs").rglob("*.json"):
        payload = json.loads(path.read_text(encoding="utf-8"))
        if "per_query" not in payload:
            continue
        assert not payload.get("smoke"), path
        assert len({q["query_id"] for q in payload["per_query"]}) == len(payload["per_query"])
        if payload.get("benchmark"):
            bench = payload["benchmark"]
            annotations = (
                ROOT / "docs" / "experiments" / "e003" / "e003-query-annotations.csv"
                if bench == "v1"
                else OUT / "benchmarks" / bench / f"queries_{bench}.csv"
            )
            assert (
                payload["annotation_sha256"] == hashlib.sha256(annotations.read_bytes()).hexdigest()
            )
            with annotations.open(encoding="utf-8") as handle:
                query_ids = {row["query_id"] for row in csv.DictReader(handle)}
            assert query_ids == {q["query_id"] for q in payload["per_query"]}, path
    checks.append(
        "Research runs are non-smoke and match their frozen annotation hashes and query sets."
    )
    docs = {}
    for letter, info in read("updated_papers_manifest.json").items():
        path = PAPERS / "updated" / info["file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == info["sha256"]
        with ZipFile(path) as archive:
            assert archive.testzip() is None, path
        doc = Document(path)
        assert len(doc.tables) == info["tables"]
        docs[letter] = doc
    assert len(docs) == 7
    checks.append("All seven revised DOCX archives reopen and preserve the original table counts.")

    e003 = read("results/e003/e003-results.json")
    cohorts = [
        "field_only",
        "temporal_only",
        "field_and_temporal",
        "neither",
        "attachment",
        "sub_paraphrase_recall_limited",
        "all",
    ]
    for row, cohort in enumerate(cohorts, 1):
        for column, arm in enumerate(("e003_f", "e003_t", "e003_ft"), 2):
            value = e003[arm]["cohorts"][cohort]["ndcg@10"]
            cell = docs["A"].tables[4].cell(row, column).text
            assert f"{value['delta']:+.4f}" in cell
            assert f"dedup {value['delta_dedup']:+.4f}" in cell
            assert f"{value['ci95'][0]:+.4f}" in cell and f"{value['ci95'][1]:+.4f}" in cell
    checks.append(
        "Paper A's E003 deltas, deduplicated sensitivity and intervals match the gate evidence."
    )
    for row, experiment in enumerate(("e004", "e005", "e006", "e007", "e008"), 1):
        c = read(f"runs/{experiment}/v1/control.json")
        t = read(f"runs/{experiment}/v1/treatment.json")
        delta = mean(q["metrics"]["ndcg@10"] for q in t["per_query"]) - mean(
            q["metrics"]["ndcg@10"] for q in c["per_query"]
        )
        assert docs["C"].tables[3].cell(row, 1).text == f"{delta:+.4f}"
        assert f"{t['timing']['summary']['p95']:.3f}" in docs["C"].tables[3].cell(row, 3).text
    checks.append("Paper C's quality deltas and observed p95 values match the paired run files.")
    e009 = read("results/e009/e009-results.json")
    assert len(e009["clean"]) == 155 and len(e009["real"]) == 146
    assert len(e009["planted"]) == 677
    bad = sum(row["decision"] != "ACCEPT" for row in e009["clean"])
    assert bad == 30
    assert abs(e009["gates"]["J-B2"]["value"] - bad / 155) < 1e-12
    assert docs["F"].tables[3].cell(8, 0).text == "All"
    assert docs["F"].tables[3].cell(8, 2).text == "677"
    for row in range(1, len(docs["F"].tables[2].rows)):
        key = docs["F"].tables[2].cell(row, 0).text
        if key in e009["gates"]:
            gate = e009["gates"][key]
            assert docs["F"].tables[2].cell(row, 3).text == str(gate["n"])
            assert docs["F"].tables[2].cell(row, 4).text == f"{gate['value']:.4f}"
        else:
            assert key == "J-H" and "NOT_EVALUABLE" in docs["F"].tables[2].cell(row, 5).text
    checks.append(
        "Paper F's clean/planted denominators and gate values match the raw diagnostic rows."
    )
    with (OUT / "benchmarks" / "v3" / "queries_v3.csv").open(encoding="utf-8") as handle:
        gold = list(csv.DictReader(handle))
    assert len(gold) == 155 and all(row["qrels_type"] == "gold" for row in gold)
    assert docs["G"].tables[3].cell(8, 3).text == "155"
    assert docs["G"].tables[5].cell(2, 1).text == "0"
    checks.append("Paper G's v3 composition contains 155 gold queries and no unaudited silver.")
    for bench, count in (("v2", 190), ("v3", 134)):
        with (OUT / "benchmarks" / bench / "label_audit" / "label_sheet.csv").open(
            encoding="utf-8"
        ) as handle:
            rows = list(csv.DictReader(handle))
        assert len(rows) == count and all(not row["human_grade"].strip() for row in rows)
        audit = read(f"benchmarks/{bench}/label_audit/label_audit.json")
        assert audit["overall"]["n"] == 0 and not audit["validated_scenarios"]
    with (OUT / "human_review" / "e009_answer_sheet.csv").open(encoding="utf-8") as handle:
        answers = list(csv.DictReader(handle))
    assert len(answers) == 40 and all(not row["would_accept"].strip() for row in answers)
    checks.append("All 324 silver-audit grades and 40 answer ratings remain genuinely blank.")
    report = {"passed": True, "checks": checks}
    (OUT / "verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    for check in checks:
        print("VERIFIED:", check)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()

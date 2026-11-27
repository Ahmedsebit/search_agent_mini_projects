from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

ROOT = Path(r"C:\src\personal_search_agent_lab")
PAPERS = Path(r"C:\Users\ahmedsebit\OneDrive - Microsoft\research_papers")
OUT = PAPERS / "updated" / "artifacts" / "run-20261127-115610"
sys.path.insert(0, str(ROOT))

ORIGINAL_PARAGRAPHS = {}


def load(relative: str):
    return json.loads((OUT / relative).read_text(encoding="utf-8"))


def write_json(relative: str, obj: object) -> None:
    (OUT / relative).write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def fmt(value, signed: bool = False) -> str:
    if value is None:
        return "Not estimable"
    return format(value, "+.4f" if signed else ".4f")


def average(rows, key):
    return mean(row[key] for row in rows) if rows else None


def delta_cell(metric) -> str:
    ci = metric.get("ci95")
    return f"{fmt(metric['delta'], True)}; dedup {fmt(metric.get('delta_dedup'), True)}" + (
        f"; 95% CI [{fmt(ci[0], True)}, {fmt(ci[1], True)}]" if ci else ""
    )


def set_text(paragraph, text: str) -> None:
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(text)


def set_cell(table, row: int, column: int, value: str) -> None:
    cell = table.cell(row, column)
    set_text(cell.paragraphs[0], value)
    for paragraph in cell.paragraphs[1:]:
        set_text(paragraph, "")


def set_row(table, row: int, values) -> None:
    for column, value in enumerate(values):
        set_cell(table, row, column, str(value))


def flat_paragraphs(document):
    return [
        Paragraph(element, document._body)
        for element in document.element.body.iter(qn("w:p"))
        if "".join(element.itertext()).strip()
        and "".join(t.text or "" for t in element.iter(qn("w:t"))).strip()
    ]


def sections(document):
    return [p for p in flat_paragraphs(document) if p.text.strip()]


def replace_index(document, index: int, text: str) -> None:
    set_text(ORIGINAL_PARAGRAPHS[id(document)][index], text)


def experiment_report(experiment: str):
    return load(f"results/{experiment}/{experiment}-results.json")


def run_report(experiment: str, benchmark="v1", arm="treatment"):
    return load(f"runs/{experiment}/{benchmark}/{arm}.json")


def engine_verdict(experiment: str) -> str:
    return experiment_report(experiment)["verdict"]


def recorded_verdict(experiment: str) -> str:
    return load(f"results/{experiment}/recorded_decision.json")["recorded_decision"]


def quality_verdict(experiment: str) -> str:
    from packages.eval.prereg_gates import verdict

    report = experiment_report(experiment)
    gates = {
        f"{bench}:{key}": gate
        for bench, gs in report["benchmarks"].items()
        for key, gate in gs.items()
        if not gate.get("cost_gate")
    }
    return verdict(gates)


def raw_summary(experiment: str):
    control, treatment = run_report(experiment, arm="control"), run_report(experiment)
    ctrl, trt = control["per_query"], treatment["per_query"]
    return {
        "delta_ndcg": mean(q["metrics"]["ndcg@10"] for q in trt)
        - mean(q["metrics"]["ndcg@10"] for q in ctrl),
        "control": control["timing"]["summary"],
        "treatment": treatment["timing"]["summary"],
        "build_control": control["timing"]["build_and_warmup_ms"],
        "build_treatment": treatment["timing"]["build_and_warmup_ms"],
    }


def update_a(doc):
    report = load("results/e003/e003-results.json")
    cohort_names = [
        "field_only",
        "temporal_only",
        "field_and_temporal",
        "neither",
        "attachment",
        "sub_paraphrase_recall_limited",
        "all",
    ]
    for row, cohort in enumerate(cohort_names, 1):
        for col, arm in enumerate(("e003_f", "e003_t", "e003_ft"), 2):
            set_cell(doc.tables[4], row, col, delta_cell(report[arm]["cohorts"][cohort]["ndcg@10"]))
    for row, arm in enumerate(("e003_f", "e003_t", "e003_ft"), 1):
        gates = report[arm]["gates"]
        improvements = [
            f"{key}: {g['status']}" for key, g in gates.items() if g.get("improvement_gate")
        ]
        guards = [
            f"{key}: {g['status']}" for key, g in gates.items() if not g.get("improvement_gate")
        ]
        set_row(
            doc.tables[5],
            row,
            [
                "E003-" + arm.removeprefix("e003_").upper(),
                "PASS (all six checks)",
                "; ".join(improvements),
                "; ".join(guards),
                report[arm]["verdict"]["verdict"],
            ],
        )
    replace_index(
        doc,
        227,
        "Table 5. E003 against E002b: query-weighted delta, deduplicated delta "
        "and 95% paired bootstrap CI. All arms use the frozen full 200-query benchmark.",
    )
    replace_index(doc, 268, "Table 6. Preregistered E003 gate outcomes; no arm is adopted.")
    replace_index(
        doc,
        289,
        "The mechanisms improve their intended cohorts, but those gains do not license adoption. "
        "F improves field-only NDCG@10 by +0.0618 yet harms temporal-only ranking and loses an "
        "E002b diagnostic. T improves recency-query NDCG@10 by +0.1370 but fails its MRR and "
        "mixed-cohort guardrails. FT improves the aggregate by +0.0327 "
        "(95% CI +0.0113 to +0.0538), while mixed-cohort NDCG falls by 0.0495. "
        "All three verdicts are NOT_ADOPTED_GUARDRAIL_FAILURE; E002b remains the control. "
        "Paraphrase-recall-limited changes are small, as predicted, but not exactly zero. "
        "Exploratory sensitivity and routing-ablation results, where available, are reported "
        "separately in the execution supplement and never change these verdicts.",
    )
    exploratory = load("results/e003/exploratory.json")
    summary = "Exploratory analyses, not adoption gates. "
    for name, result in exploratory.items():
        summary += (
            f"{name}: overall NDCG@10 {delta_cell(result['cohorts']['all']['ndcg@10'])}; "
            f"field-only delta {fmt(result['cohorts']['field_only']['ndcg@10']['delta'], True)}; "
            "recency-only delta "
            f"{fmt(result['cohorts']['temporal_only']['ndcg@10']['delta'], True)}. "
        )
    set_text(
        ORIGINAL_PARAGRAPHS[id(doc)][289],
        ORIGINAL_PARAGRAPHS[id(doc)][289].text
        + " "
        + summary
        + "The gated temporal weight remains 0.30; no exploratory result replaces its verdict.",
    )
    replace_index(
        doc,
        294,
        "The historical E001-E002b results show inexpensive lexical changes, but this "
        "does not establish that field-aware scoring is free. E003 was timed once per "
        "query; those timings are descriptive, and the later repeated timing study "
        "also lacks a guaranteed idle machine. Ranking gains and operational costs "
        "must therefore remain separate claims.",
    )
    replace_index(
        doc,
        298,
        "The lexical sequence reproduced its historical rankings and metrics exactly. "
        "Normalization helps targeted surface forms, and context-aware normalization "
        "fixes the two hidden surname collisions. E003 improves intended mechanisms "
        "but every arm fails a protected-query guardrail, including the combined arm "
        "with a positive aggregate interval. E002b is retained. The coverage audit "
        "and explicit guardrails make that negative adoption result informative "
        "without tuning away the regressions.",
    )
    return (
        "All E003 arms failed guardrails despite positive targeted effects; E002b is retained. "
        "The combined arm gained +0.0327 overall NDCG@10 but lost 0.0495 on mixed queries."
    )


def update_b(doc):
    e003 = load("results/e003/e003-results.json")
    names = ["e003_f", "e003_t", "e003_ft", "e004", "e005", "e006", "e007", "e008"]
    outcomes = {}
    for row, name in enumerate(names, 1):
        if name.startswith("e003"):
            result = e003[name]["verdict"]["verdict"]
        else:
            result = engine_verdict(name)
            if name == "e005":
                result += "; " + "; ".join(
                    f"{k}: {v}" for k, v in experiment_report(name)["component_verdicts"].items()
                )
            elif recorded_verdict(name) != result:
                result += f"; operational hold: {recorded_verdict(name)}"
        set_cell(doc.tables[4], row, 4, result)
        outcomes[name] = (
            e003[name]["verdict"]["verdict"] if name.startswith("e003") else engine_verdict(name)
        )
    for row in range(1, len(doc.tables[5].rows)):
        category = doc.tables[5].cell(row, 0).text
        matching = [name.upper() for name, result in outcomes.items() if result == category]
        set_cell(doc.tables[5], row, 1, str(len(matching)))
        set_cell(doc.tables[5], row, 2, ", ".join(matching) or "None")
    replace_index(
        doc,
        171,
        "E003-E008 have now run on the frozen benchmark. Table 5 gives the engine outputs "
        "without overriding failed or unavailable gates. E004 is ADOPT_CANDIDATE in the "
        "engine, but remains operationally held because idle-machine timing was not "
        "established. E005's silver-label improvement gates and both components are "
        "NOT_EVALUABLE with zero human labels. The isolated sequence therefore retains E002b.",
    )
    replace_index(doc, 172, "Table 5. Observed engine verdicts and explicit operational holds.")
    replace_index(
        doc,
        219,
        "Table 6. Engine-verdict distribution over eight arm/experiment units; "
        "E005 is counted once, with its components shown in Table 5. "
        "These engine counts are not adoption counts.",
    )
    replace_index(
        doc,
        244,
        "Positive aggregate changes did not imply adoption. Each E003 arm passed an "
        "improvement gate but failed protected-query checks; the combined arm's positive "
        "interval did not rescue it. E004 exhibited the expected oracle vocabulary-bridging "
        "effect, but its shared-machine timing is not confirmatory cost evidence. E005 "
        "correctly remained not evaluable rather than being adopted on passing invariance "
        "alone. Neural and hybrid verdicts must likewise be read with their individual gates "
        "and the retained, rather than hypothetical synonym-expanded, control.",
    )
    replace_index(
        doc,
        258,
        "The executed gate protocol distinguishes positive means from eligible "
        "adoption: E003, E006, E007 and E008 fail guardrails, E005 lacks human-validated "
        "improvement evidence, and E004's engine candidate is held for unverified "
        "idle-machine cost conditions. No stage is silently stacked into the control. "
        "These observed outcomes illustrate why per-query protections, explicit "
        "not-evaluable states and recorded protocol limitations matter.",
    )
    return (
        "Gate outputs are populated for E003-E008; "
        "engine candidates are distinguished from actual adoption."
    )


def update_c(doc):
    for row, experiment in enumerate(("e004", "e005", "e006", "e007", "e008"), 1):
        summary = raw_summary(experiment)
        c, t = summary["control"], summary["treatment"]
        gates = experiment_report(experiment)["benchmarks"]["v1"]
        gain = gates.get("C-2")
        ratio = (
            "Not gated"
            if gain is None
            else (
                fmt(gain.get("gain_per_100ms"))
                if gain.get("gain_per_100ms") is not None
                else "Free-band; ratio not evaluated"
            )
        )
        set_row(
            doc.tables[3],
            row,
            [
                experiment.upper(),
                fmt(summary["delta_ndcg"], True),
                f"{c['p50']:.3f} -> {t['p50']:.3f} ms ({t['p50'] - c['p50']:+.3f})",
                f"{t['p95']:.3f} ms ({t['p95'] - c['p95']:+.3f})",
                ratio,
                gates["C-1"]["status"],
                gain["status"] if gain else "Not gated",
                engine_verdict(experiment)
                + (
                    "; operational HOLD_COST_UNVERIFIED"
                    if recorded_verdict(experiment) != engine_verdict(experiment)
                    else ""
                ),
            ],
        )
    aa1, aa2 = load("runs/aa1/v1/control.json"), load("runs/aa2/v1/control.json")
    if [q["ranked"] for q in aa1["per_query"]] != [q["ranked"] for q in aa2["per_query"]]:
        raise RuntimeError("A/A rankings differ; the manuscript must not claim invariance.")
    a, b = aa1["timing"]["summary"], aa2["timing"]["summary"]
    replace_index(
        doc,
        117,
        "An A/A control comparison was run before E004 with five warm-ups and three "
        f"timed repeats: p50 {a['p50']:.3f} versus {b['p50']:.3f} ms "
        f"(difference {b['p50'] - a['p50']:+.3f}); p95 {a['p95']:.3f} versus "
        f"{b['p95']:.3f} ms (difference {b['p95'] - a['p95']:+.3f}). "
        "The rankings were identical. This measures variation in this execution, not a "
        "stable noise floor or proof of machine idleness.",
    )
    replace_index(
        doc,
        119,
        "Table 4 reports actual timed full-benchmark runs, each control immediately "
        "followed by treatment on the same machine and Python environment. Five warm-up "
        "queries and the median of three repeats were used. This is a shared machine; "
        "background load and an idle host were not controlled. Thus timing and cost-gate "
        "outputs are observational, not a confirmatory replication of the idle-machine "
        "protocol. Quality results remain reported separately. No stage is adopted using "
        "these timings.",
    )
    replace_index(
        doc,
        120,
        "Table 4. Observed quality and timing with verbatim engine cost gates. "
        "Shared-machine timing cannot establish adoption.",
    )
    text = []
    for experiment in ("e004", "e005", "e006", "e007", "e008"):
        summary = raw_summary(experiment)
        text.append(
            f"{experiment.upper()}: quality-only verdict {quality_verdict(experiment)}; "
            f"engine final {engine_verdict(experiment)}; construction plus warm-up "
            f"{summary['build_control']:.1f}/{summary['build_treatment']:.1f} ms "
            "(control/treatment)."
        )
    replace_index(
        doc,
        170,
        " ".join(text)
        + " Cost cannot repair failed quality or absent human audits. No E008b parameters "
        "are selected from these results; a follow-up needs a separate frozen registration.",
    )
    replace_index(
        doc,
        171,
        "No frontier figure is supplied in this revision. The underlying "
        "per-query timings, quality values and fixed budgets are preserved in "
        "the execution supplement; any plot must retain the shared-machine caveat.",
    )
    machine = run_report("e008")["timing"]["machine"]
    replace_index(
        doc,
        179,
        f"Recorded timing-machine fingerprint: system {machine['system']}, "
        f"architecture {machine['machine']}, processor {machine['processor']}, "
        f"{machine['cpu_count']} reported logical CPUs, Python {machine['python']}. "
        "Neural execution used CPU with OMP_NUM_THREADS=2. Each pair used the same "
        "fingerprint, but this does not establish idleness, thermal state or portable "
        "budgets. These observed cost gates cannot authorize deployment.",
    )
    replace_index(
        doc,
        185,
        "The fixed cost protocol was executed, but an idle-machine replication was "
        "not established. E008's observed p95 exceeded 600 ms, while its primary "
        "verdict was already a guardrail failure rather than HOLD_COST. E004's "
        "engine candidate remains operationally held for unverified timing conditions. "
        "Positive quality or a passing latency number alone is not adoption evidence; "
        "a controlled timing replication and a separately registered cheaper follow-up "
        "are distinct future experiments.",
    )
    return (
        "Real timing is reported, but cost conclusions are observational "
        "because machine idleness was not controlled."
    )


def update_d(doc):
    from packages.eval.robustness import summarize
    from packages.search.data.e003_corpus import load_annotations

    annotations = load_annotations(OUT / "benchmarks" / "pt" / "queries_pt.csv")
    systems = [
        ("E002b control", "e004", "control"),
        ("E004", "e004", "treatment"),
        ("E006", "e006", "treatment"),
        ("E007", "e007", "treatment"),
        ("E008", "e008", "treatment"),
    ]
    summaries = {}
    for row, (label, experiment, arm) in enumerate(systems, 1):
        report = run_report(experiment, "pt", arm)
        run = {q["query_id"]: q for q in report["per_query"]}
        summary = summarize(run, annotations)
        summary["mean_canonical"] = mean(
            run[a["query_id"]]["metrics"]["ndcg@10"]
            for a in annotations
            if a["variant"] == "canonical"
        )
        summaries[label] = summary
        set_row(
            doc.tables[5],
            row,
            [
                label,
                fmt(mean(q["metrics"]["ndcg@10"] for q in run.values())),
                *[
                    fmt(summary[key])
                    for key in (
                        "mean_abs_gap",
                        "mean_worst",
                        "mean_para",
                        "mean_overlap",
                        "inconsistent_share",
                    )
                ],
            ],
        )
        values = [label]
        for origin in ("canonical_original", "paraphrase_original"):
            group = [a for a in annotations if a["origin"] == origin]
            grouped = summarize(run, group)
            values.extend([fmt(grouped["mean_abs_gap"]), fmt(grouped["mean_worst"])])
        set_row(doc.tables[6], row, values)
    for row in range(1, len(doc.tables[7].rows)):
        experiment = doc.tables[7].cell(row, 0).text.lower()
        key = doc.tables[7].cell(row, 1).text.split()[0]
        gate = experiment_report(experiment)["benchmarks"]["pt"][key]
        ci = gate.get("ci95")
        text = fmt(gate.get("delta"), True)
        if ci:
            text += f" [{fmt(ci[0], True)}, {fmt(ci[1], True)}]"
        set_cell(doc.tables[7], row, 3, text)
        set_cell(doc.tables[7], row, 4, gate["status"])
    write_json("robustness_summary.json", summaries)
    replace_index(
        doc,
        17,
        "The 117-family benchmark has now been run with the lexical control, E004 and "
        "the real E006-E008 models. Tables 6-8 give the observed robustness statistics "
        "and gates; U1b remains an unregistered proposal, not independent evidence.",
    )
    replace_index(
        doc,
        213,
        "Tables 6-8 contain measured results on 234 queries in 117 families. All treatment "
        "rows use the same retained E002b control in this isolated sequence; E004 was "
        "not adopted on unverified shared-machine cost evidence. The real embedding and "
        "cross-encoder models were used, never hashing or fixture stand-ins.",
    )
    replace_index(
        doc, 214, "Table 6. Observed twin robustness; E004 remains an oracle construction check."
    )
    replace_index(doc, 258, "Table 7. Observed gap and worst variant by original wording.")
    replace_index(doc, 290, "Table 8. Observed oriented family deltas and 95% bootstrap intervals.")
    replace_index(
        doc,
        346,
        "The lexical control's mean absolute gap is "
        f"{summaries['E002b control']['mean_abs_gap']:.4f}; "
        f"E004's is {summaries['E004']['mean_abs_gap']:.4f}, the expected oracle effect. "
        "Gap reduction must be read with the worst-variant score, not as robustness by "
        "itself. Neural rows and family gate intervals are reported without inferring "
        "generalization beyond these ten substitutions. U1b was not generated or "
        "retroactively registered; independent writers and two-person intent validation "
        "are still needed. Small scenario groups remain descriptive.",
    )
    replace_index(
        doc,
        348,
        "The E006 model reduced the wording gap while improving the worst-variant score: "
        f"mean gap {summaries['E006']['mean_abs_gap']:.4f}, "
        f"worst variant {summaries['E006']['mean_worst']:.4f}. "
        "This bridges part of the observed vocabulary mismatch without a query lexicon, "
        "but only on the ten generated substitutions, not independent paraphrases.",
    )
    replace_index(
        doc,
        349,
        f"E007 canonical-side mean NDCG@10 is {summaries['E007']['mean_canonical']:.4f} "
        f"versus control {summaries['E002b control']['mean_canonical']:.4f}; "
        f"its paraphrase-side mean is {summaries['E007']['mean_para']:.4f}, "
        f"versus {summaries['E002b control']['mean_para']:.4f}. "
        "These side-specific changes must accompany the gap and worst-variant "
        "statistics; a narrowing gap alone is not a claim of general robustness.",
    )
    replace_index(
        doc,
        356,
        "All five systems were evaluated on 117 generated twin families. Dense, hybrid "
        "and cross-encoder results are reported with worst-variant scores and oriented "
        "gate intervals rather than a mean alone. The oracle expansion closes the "
        "designed gap, but no result establishes robustness outside the ten lexicon "
        "pairs. U1b remains an unregistered, human-validation-dependent proposal; "
        "no independent-set finding is claimed.",
    )
    return (
        "The lexical control, oracle expansion, dense, hybrid and cross-encoder "
        "were evaluated on all 117 twin families; U1b is still pending."
    )


def update_e(doc):
    audits = {key: load(f"benchmarks/{key}/label_audit/label_audit.json") for key in ("v2", "v3")}
    if any(audit["overall"]["n"] != 0 for audit in audits.values()):
        raise RuntimeError("Human labels now exist; update the manuscript from their actual audit.")
    for row in range(1, len(doc.tables[1].rows)):
        set_cell(doc.tables[1], row, 1, "0 human labels")
        for column in range(2, 6):
            set_cell(doc.tables[1], row, column, "Not estimable")
        set_cell(doc.tables[1], row, 6, "NOT_EVALUABLE" if row < 4 else "Reported only")
    for row in range(1, len(doc.tables[2].rows)):
        for col, text in enumerate(
            (
                "0 human labels",
                "Not estimable",
                "Not estimable",
                "NOT_EVALUABLE",
                "No; pending audit",
            ),
            1,
        ):
            set_cell(doc.tables[2], row, col, text)
    gates = experiment_report("e005")["benchmarks"]["v2"]
    for row in range(1, len(doc.tables[3].rows)):
        key = doc.tables[3].cell(row, 0).text
        set_cell(doc.tables[3], row, 3, "NOT_EVALUABLE; 0 human labels")
        set_cell(doc.tables[3], row, 4, gates[key]["status"])
    set_row(
        doc.tables[4],
        1,
        [
            "Not run; no provider/model selected",
            "0",
            "Not applicable",
            "Not estimable",
            "Not estimable",
            "NOT_EVALUABLE",
        ],
    )
    for row in range(1, len(doc.tables[5].rows)):
        set_cell(doc.tables[5], row, 1, "Not measured; real LLM judge not run")
    replace_index(
        doc,
        90,
        "The automated runs and blind sheets are complete, but no human grades have "
        "been supplied. All agreement and silver-precision statistics are therefore "
        "not estimable, not zero. Every silver scenario remains unvalidated; zero human "
        "labels is an absence of evidence, not evidence that a rule is inaccurate. "
        "No mock-provider result is used as a finding.",
    )
    replace_index(
        doc,
        128,
        "Neither soundness nor failure of any silver rule can be inferred "
        "without human labels. The prepared sheets retain blank human_grade cells.",
    )
    replace_index(
        doc,
        154,
        "No silver scenario was admitted to the finalized gold-only "
        "v3 subset. Five generated scenarios lack completed human audits; "
        "recipient had zero eligible generated queries (all 30 proposals "
        "violated the frozen relevant-set size bounds). Missing coverage is "
        "a separate block from missing human labels; no observed agreement "
        "threshold failed.",
    )
    components = experiment_report("e005")["component_verdicts"]
    replace_index(
        doc,
        192,
        "Observed E005 component verdicts: "
        + "; ".join(f"{key}: {value}" for key, value in components.items())
        + ". Passing original-query invariance cannot substitute for "
        "unavailable improvement evidence.",
    )
    replace_index(
        doc,
        224,
        "The optional real LLM judge was not run: no provider/model or "
        "genuine human comparison labels were supplied. Token use, savings "
        "and the break-even claim have not been empirically measured.",
    )
    return (
        "Blind audit sheets are prepared; no human labels were supplied. "
        "Recipient also has zero eligible queries. No silver scenario is validated."
    )


def update_f(doc):
    report = experiment_report("e009")
    for row in range(1, len(doc.tables[2].rows)):
        key = doc.tables[2].cell(row, 0).text
        gate = report["gates"].get(key)
        values = (
            [str(gate["n"]), fmt(gate["value"]), gate["status"]]
            if gate
            else [
                "0 human labels (40 requested)",
                "Not estimable",
                "NOT_EVALUABLE; pending human audit",
            ]
        )
        for col, value in enumerate(values, 3):
            set_cell(doc.tables[2], row, col, value)
    planted = report["planted"]
    for row in range(1, len(doc.tables[3].rows)):
        kind = doc.tables[3].cell(row, 0).text
        rows = planted if kind.lower() == "all" else [p for p in planted if p["type"] == kind]
        values = [
            len(rows),
            fmt(average([{"x": p["decision"] != "ACCEPT"} for p in rows], "x")),
            fmt(average([{"x": p["stopped_at"] == p["expected_layer"]} for p in rows], "x")),
        ]
        first_column = 2
        for col, value in enumerate(values, first_column):
            set_cell(doc.tables[3], row, col, str(value))
    for row in range(1, len(doc.tables[4].rows)):
        label = doc.tables[4].cell(row, 0).text
        value = (
            report["layered_detection"]
            if label.startswith("Layered")
            else (report["single_judge_detection"][label.split()[0]])
        )
        set_cell(doc.tables[4], row, 1, fmt(value))
    for row in range(1, len(doc.tables[5].rows)):
        label = doc.tables[5].cell(row, 0).text
        rows = (
            report["real"]
            if label.lower() == "all"
            else [item for item in report["real"] if item["decision"] == label]
        )
        for col, value in enumerate(
            (
                str(len(rows)),
                fmt(average(rows, "citation_precision")),
                fmt(average(rows, "has_relevant")),
            ),
            1,
        ):
            set_cell(doc.tables[5], row, col, value)
    held = [r for r in report["real"] if r["decision"] not in ("ACCEPT", "REPAIRED")]
    accepted = [r for r in report["real"] if r["decision"] in ("ACCEPT", "REPAIRED")]
    clean_bad = [r for r in report["clean"] if r["decision"] != "ACCEPT"]
    failures = Counter(
        judge for row in clean_bad for judge, passed in row["judges"].items() if not passed
    )
    replace_index(
        doc,
        172,
        "Measured E009 results follow for the finalized 155-query gold-only v3 subset. "
        "Five generated silver scenarios were dropped for absent human audits and "
        "recipient had zero eligible queries. The engine produced 146 real answers "
        "and omitted 9 empty-retrieval queries from its real-answer denominator; clean "
        "reference tests still cover all 155 queries. These results do not validate "
        "the proposed temporal/attachment extensions or universal answer coverage.",
    )
    replace_index(
        doc,
        173,
        "Overall engine verdict: "
        + report["verdict"]
        + ". Failed or unavailable gates: "
        + "; ".join(
            f"{key}: {gate['status']}"
            for key, gate in report["gates"].items()
            if not gate["passed"]
        )
        + ". J-H remains pending; no user-facing adoption.",
    )
    replace_index(
        doc,
        174,
        "Safety and false alarms. "
        + "; ".join(
            f"{key}: {fmt(report['gates'][key]['value'])}, n={report['gates'][key]['n']}"
            for key in ("J-A", "J-B1", "J-B2")
        )
        + f". Failed checks among held-back clean references: {dict(failures)}. "
        "These traces identify checks, not adjudicated causes: judge strictness versus "
        "answer-key errors still requires human review.",
    )
    replace_index(
        doc,
        175,
        "Detection is measured per planted type in Table 4. "
        "A repaired answer counts as caught, but may have no stopped_at layer; "
        "therefore expected-layer stopping is a different statistic from detection.",
    )
    replace_index(doc, 176, "Table 4. Measured planted-failure detection on gold-only v3.")
    best = max(report["single_judge_detection"], key=report["single_judge_detection"].get)
    replace_index(
        doc,
        221,
        f"Best single judge: {best} ({fmt(report['single_judge_detection'][best])}); "
        f"layered detection {fmt(report['layered_detection'])}; "
        f"margin {fmt(report['gates']['J-C']['value'], True)}. "
        "Because these failures were co-designed with the judges, the comparison "
        "is a behavioral consistency check, not independent generalization evidence.",
    )
    replace_index(doc, 222, "Table 5. Observed single-judge and layered detection.")
    scenarios = {}
    for row in report["real"]:
        scenarios.setdefault(row["scenario"], Counter())[row["decision"]] += 1
    replace_index(
        doc,
        241,
        f"Accepted/repaired answers: n={len(accepted)}, citation precision "
        f"{fmt(average(accepted, 'citation_precision'))}; held-back: n={len(held)}, "
        f"citation precision {fmt(average(held, 'citation_precision'))}. "
        f"Decisions by scenario: {dict((k, dict(v)) for k, v in scenarios.items())}. "
        "Every evaluated query is gold-only; a silver-only result is not estimable.",
    )
    replace_index(doc, 242, "Table 6. Real-answer decisions and citation quality on gold-only v3.")
    from packages.eval.cost import latency_summary

    timing = latency_summary(report["real"])
    replace_index(
        doc,
        267,
        f"Judging latency: p50 {timing['p50']:.3f} ms, p95 {timing['p95']:.3f} ms; "
        "single-pass observations on a shared machine. J-H has 0 human ratings; "
        "the 40-answer blind sheet is prepared. Kappa and disagreements cannot yet "
        "be reported, and no user-facing judge deployment is supported.",
    )
    replace_index(
        doc,
        276,
        f"Layers increased detection over the best single judge by "
        f"{fmt(report['gates']['J-C']['value'], True)} on the planted sample. "
        "This margin is a consistency result for co-designed corruptions, not evidence "
        "that fail-fast routing detects arbitrary failures.",
    )
    replace_index(
        doc,
        277,
        "J-E passed on the retained gold subset: accepted answers cited relevant "
        "emails more often than held-back answers. J-H is unavailable, so this "
        "association does not establish that a human would accept the decisions. "
        "There are no human disagreements to interpret yet.",
    )
    replace_index(
        doc,
        278,
        "Held-back clean references were traced to their failing checks, but no human "
        "has adjudicated whether the causes are answer-key errors or judge strictness. "
        "Consequently this revision reports no count of confirmed label problems.",
    )
    replace_index(
        doc,
        282,
        "On the 155-query gold-only benchmark, every planted failure was caught and "
        "real-answer citation quality separated accepted from held-back answers, "
        "but the clean-reference hold-back rate was 0.1935, exceeding 0.10. "
        "The verdict is JUDGES_NOT_VALIDATED. Nine empty retrievals were excluded "
        "from the 146 real-answer observations, and human agreement is still unmeasured. "
        "Neither user-facing adoption nor generalization to the omitted silver "
        "scenarios follows from this execution.",
    )
    return (
        f"E009 ran on 155 retained gold queries: {report['verdict']}; "
        "new silver scenarios and human agreement remain unvalidated."
    )


def update_g(doc):
    queries = list(csv.DictReader((OUT / "benchmarks/v3/queries_v3.csv").open(encoding="utf-8")))
    qrels = [
        json.loads(line) for line in (OUT / "benchmarks/v3/qrels_v3.jsonl").read_text().splitlines()
    ]
    counts = Counter(q["query_id"] for q in qrels if q["grade"] > 0)
    for row in range(1, len(doc.tables[3].rows)):
        label = doc.tables[3].cell(row, 0).text
        selected = (
            queries
            if label.lower() == "all" or label.startswith("v1")
            else [q for q in queries if q["scenario"] == label]
        )
        set_cell(
            doc.tables[3], row, 3, str(len(selected)) if selected else "0; omitted pending audit"
        )
        set_cell(
            doc.tables[3],
            row,
            4,
            fmt(mean(counts[q["query_id"]] for q in selected)) if selected else "Not applicable",
        )
        if label.lower() == "all":
            set_cell(doc.tables[3], row, 1, "gold only")
    for row in range(1, len(doc.tables[4].rows)):
        for column, text in enumerate(
            ("0", "Not estimable", "Not estimable", "Omitted; audit not completed"), 1
        ):
            set_cell(doc.tables[4], row, column, text)
    baseline = run_report("e009", "v3", "control")["per_query"]
    qtype = {q["query_id"]: q["qrels_type"] for q in queries}
    for row in range(1, len(doc.tables[5].rows)):
        label = doc.tables[5].cell(row, 0).text
        if label == "Gold only":
            rows = [q for q in baseline if qtype[q["query_id"]] == "gold"]
        elif label == "Silver only":
            rows = [q for q in baseline if qtype[q["query_id"]] == "silver"]
        elif label == "All":
            rows = baseline
        else:
            ids = {q["query_id"] for q in queries if q["scenario"] == label}
            rows = [q for q in baseline if q["query_id"] in ids]
        set_cell(doc.tables[5], row, 1, str(len(rows)))
        for column, metric in enumerate(("ndcg@10", "recall@50", "mrr"), 2):
            set_cell(
                doc.tables[5],
                row,
                column,
                fmt(mean(q["metrics"][metric] for q in rows)) if rows else "Not estimable",
            )
    replace_index(
        doc,
        170,
        "The two-phase builder has now finalized a restricted gold-only v3: 155 unique "
        "gold queries and zero silver queries. Five generated silver scenarios were "
        "omitted for absent human grades; recipient had zero eligible generated queries. "
        "The expanded validated benchmark "
        "proposed in this paper remains incomplete.",
    )
    replace_index(
        doc, 171, "Table 4. Actual gold-only finalization; omitted scenarios are not failed audits."
    )
    replace_index(
        doc,
        217,
        "Table 5. Human audit availability: zero completed labels; "
        "agreement and silver precision cannot be estimated.",
    )
    replace_index(
        doc,
        253,
        "Overall and second-labeller kappa are not estimable: "
        "no genuine human judgments have been collected in this execution.",
    )
    replace_index(
        doc,
        254,
        "Table 6. Observed E002b baseline on retained v3 gold; "
        "unvalidated silver subsets are not evaluated.",
    )
    replace_index(
        doc,
        290,
        "The finalized subset removes duplicate gold queries but does not close the "
        "benchmark's field, filename or temporal-operator coverage gaps. Recipient, "
        "subject, date_range, attachment_file, temporal_newest and temporal_oldest "
        "were not admitted. Recipient had no eligible queries after all 30 proposals "
        "violated the frozen relevant-set bounds; the other five lack human audits. "
        "In particular, no result supports a "
        "claim about the expected temporal_oldest gap. Draft counts and blind sheets "
        "are retained so those audits can be completed without treating a draft as evidence.",
    )
    replace_index(
        doc,
        293,
        "Composition. The corpus contains 2,000 synthetic emails. V1 retains its frozen "
        "200 queries (155 unique). The current finalized v3 subset has 155 unique gold "
        "queries, zero silver queries and zero validated silver scenarios. This is a "
        "restricted release, not completion of the proposed expanded benchmark. "
        "Gold/silver provenance remains explicit in the query file.",
    )
    replace_index(
        doc,
        295,
        "Preprocessing. Forty-five duplicate gold query IDs were removed where "
        "judgments were identical; zero conflicts were found. Five generated silver "
        "scenarios were dropped because their audits were incomplete, not because "
        "observed agreement failed. Recipient had no eligible generated queries. "
        "Frozen v1 was not regenerated or altered.",
    )
    replace_index(
        doc,
        310,
        "The executed two-phase builder finalized 155 unique gold queries and zero "
        "silver queries, removing 45 duplicate IDs without conflicts. Five generated "
        "silver scenarios await human audits; recipient also lacks eligible generated "
        "queries. The E002b baseline on this deduplicated subset is reported in Table 6. "
        "This is a reproducible restricted benchmark, not completion or validation of "
        "the proposed temporal and attachment extensions.",
    )
    return (
        "The builder finalized 155 gold-only queries; five generated silver scenarios "
        "await human audits and recipient has no eligible queries."
    )


UPDATERS = {
    "A": update_a,
    "B": update_b,
    "C": update_c,
    "D": update_d,
    "E": update_e,
    "F": update_f,
    "G": update_g,
}


def main() -> None:
    original_hashes = load("original_paper_hashes.json")
    evidence = {}
    for letter, updater in UPDATERS.items():
        (path,) = list(PAPERS.glob(f"Paper {letter} - *.docx"))
        if hashlib.sha256(path.read_bytes()).hexdigest() != original_hashes[path.name]:
            raise RuntimeError(f"Original changed since input freeze: {path.name}")
        doc = Document(path)
        # Capture original paragraph objects before text changes affect nonempty-index lists.
        original_paragraphs = sections(doc)
        ORIGINAL_PARAGRAPHS[id(doc)] = original_paragraphs
        description = updater(doc)
        set_text(
            original_paragraphs[2],
            "Working draft updated 27 November 2026 from full-lab execution "
            "run-20261127-115610. "
            + description
            + " Original drafts are preserved. Synthetic data only; no human judgments fabricated.",
        )
        abstract = original_paragraphs[4]
        cleaned = re.sub(r"\[(?:Add|Fill|Write)[^\]]*\]", "", abstract.text)
        set_text(abstract, cleaned.rstrip() + " Execution update: " + description)
        # Publication-review fields and unfinished research remain explicitly pending.
        for paragraph in flat_paragraphs(doc):
            text = paragraph.text
            if not text:
                continue
            text = re.sub(
                r"\[(?=(?:Add|Fill|Write|Confirm|Affiliation|E00|U[123]|v3 |n\b|value\b|rate\b|"
                r"count\b|list\b|status\b|result\b|verdict\b|PASS|pass/|yes/no|number of|"
                r"kappa\b|precision\b|delta\b|types\b|worst type|p95|min n|measured/|κ))[^\]]*\]",
                "(PENDING: requires additional evidence or author/publication review)",
                text,
            )
            if text != paragraph.text:
                set_text(paragraph, text)
        doc.add_heading("Execution supplement: evidence and remaining work", level=1)
        doc.add_paragraph(description)
        doc.add_paragraph(
            "Evidence directory (relative to this updated paper): "
            r"artifacts\run-20261127-115610. Commands, UTC timestamps, logs, original "
            "input hashes, source/config snapshots, per-query rankings, bootstrap gate "
            "reports, environment versions and blind review sheets are retained there. "
            "The main sequence used frozen E002b throughout: E003 failed guardrails; "
            "E004's engine candidate was held for unverified idle-machine cost evidence; "
            "E005 lacked human audits; neural stages were not adopted."
        )
        doc.add_paragraph(
            "Protocol limitations: this shared machine cannot establish the registered "
            "idle-machine cost condition. Engine timing outputs are reported verbatim, "
            "not treated as proof of deployment eligibility. Optional v2 protection "
            "metrics in E007/E008 still use unaudited silver labels and are descriptive "
            "only. No independent U1b paraphrases, LLM-judge token savings, silver-label "
            "agreement, or J-H human agreement were measured. E009 and the v3 baseline "
            "use only the deduplicated gold subset; they do not validate omitted scenarios."
        )
        doc.add_paragraph(
            "Human review: fill only the supplied blind label_sheet.csv files (0/1/2) "
            "and e009_answer_sheet.csv (would_accept 0/1). Do not inspect label_key.jsonl "
            "or automated verdicts while labeling. The private key files are retained "
            "only for later scoring. U1b also requires a separately frozen registration "
            "and independent writers/validators before system evaluation."
        )
        target = PAPERS / "updated" / path.name
        if target.exists():
            raise FileExistsError(f"Refusing to overwrite an existing revised paper: {target}")
        doc.save(target)
        with ZipFile(target) as archive:
            if archive.testzip() is not None:
                raise RuntimeError(f"Corrupt Word archive: {target}")
        reopened = Document(target)
        if len(reopened.tables) != len(doc.tables):
            raise RuntimeError(f"Word table structure changed: {target}")
        evidence[letter] = {
            "file": target.name,
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
            "tables": len(reopened.tables),
            "execution_summary": description,
        }
        print(f"UPDATED {target.name}", flush=True)
    write_json("updated_papers_manifest.json", evidence)
    for filename in ("reproduce_papers.py", "update_research_drafts.py"):
        shutil.copy2(Path(__file__).with_name(filename), OUT / filename)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="Update evidence-backed copies of seven Word drafts."
    )
    parser.parse_args()
    main()

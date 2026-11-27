from __future__ import annotations

import subprocess
import sys
from pathlib import Path

PROJECTS = (
    "e001_document_search",
    "e002_support_ticket_normalization",
    "e003_handoff_email_search",
    "e004_product_synonyms",
    "e005_incident_filters",
    "e006_semantic_knowledge_search",
    "e007_hybrid_developer_search",
    "e008_policy_reranking",
    "e009_grounded_kb_answers",
)


def main() -> int:
    root = Path(__file__).resolve().parent
    for name in PROJECTS:
        folder = root / name
        commands = [[sys.executable, "-m", "unittest", "-v"]]
        demo = [sys.executable, "demo.py"]
        if name.startswith(("e006", "e007", "e008")):
            demo += ["--backend", "fixture"]
        commands.append(demo)
        for command in commands:
            result = subprocess.run(
                command, cwd=folder, capture_output=True, text=True, encoding="utf-8"
            )
            if result.returncode:
                print(f"FAIL {name}: {' '.join(command[1:])}", flush=True)
                print(result.stdout)
                print(result.stderr, file=sys.stderr)
                return result.returncode
        print(f"PASS {name}: tests and offline demo", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

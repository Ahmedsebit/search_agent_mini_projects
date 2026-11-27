from __future__ import annotations

import argparse
import json
from pathlib import Path

from lexical import BM25, load_documents
from metrics import evaluate


def main() -> None:
    parser = argparse.ArgumentParser(description="E001: engineering document BM25 search")
    parser.add_argument("query", nargs="?", default="cache latency")
    parser.add_argument("--evaluate", action="store_true")
    args = parser.parse_args()
    documents = load_documents()
    index = BM25(documents)
    titles = {d.id: d.title for d in documents}
    for hit in index.search(args.query):
        print(f"{hit.id:12} {hit.score:.4f}  {titles[hit.id]}")
    if args.evaluate:
        benchmark = json.loads(Path(__file__).with_name("benchmark.json").read_text("utf-8"))
        for case in benchmark:
            ids = [hit.id for hit in index.search(case["query"])]
            print(case["query"], evaluate(ids, case["relevance"]))


if __name__ == "__main__":
    main()

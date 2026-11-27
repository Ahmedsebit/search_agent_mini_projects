import argparse
import json

from benchmark import silver_benchmark
from lexical import load_documents
from search import IncidentSearch


def main() -> None:
    parser = argparse.ArgumentParser(description="E005: structured incident search")
    parser.add_argument(
        "query",
        nargs="?",
        default="service:payments since:2026-03-01 before:2026-04-01 latency",
    )
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    documents = load_documents()
    for hit in IncidentSearch(documents).search(args.query):
        print(f"{hit.id:12} {hit.score:.4f}")
    if args.benchmark:
        print(json.dumps(silver_benchmark(documents), indent=2))
        print("SILVER LABELS: validate a blind human sample before making quality claims.")


if __name__ == "__main__":
    main()

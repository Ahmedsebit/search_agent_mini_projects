import argparse

from lexical import load_documents
from search import HandoffSearch


def main() -> None:
    parser = argparse.ArgumentParser(description="E003: separate field and recency effects")
    parser.add_argument("query", nargs="?", default="latest Atlas handoff from Alice Morgan")
    parser.add_argument(
        "--arm", choices=["control", "field", "temporal", "combined"], default="combined"
    )
    args = parser.parse_args()
    search = HandoffSearch(load_documents())
    hits = search.search(
        args.query,
        field_aware=args.arm in {"field", "combined"},
        temporal=args.arm in {"temporal", "combined"},
    )
    print(f"Arm: {args.arm}; fixed reference time: {search.reference}")
    for hit in hits:
        print(f"{hit.id:12} {hit.score:.4f}  {search.times[hit.id].isoformat()}")


if __name__ == "__main__":
    main()

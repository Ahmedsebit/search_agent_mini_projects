import argparse

from lexical import load_documents
from search import ProductSearch


def main() -> None:
    parser = argparse.ArgumentParser(description="E004: controlled catalog synonym expansion")
    parser.add_argument("query", nargs="?", default="portable computer")
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    hits, rewritten = ProductSearch(load_documents()).search(args.query, enabled=not args.baseline)
    print(f"Expanded query: {rewritten!r}")
    for hit in hits:
        print(f"{hit.id:12} {hit.score:.4f}")


if __name__ == "__main__":
    main()

import argparse

from lexical import load_documents
from search import TicketSearch


def main() -> None:
    parser = argparse.ArgumentParser(description="E002/E002b: normalize support-ticket queries")
    parser.add_argument("query", nargs="?", default="auth pasword")
    parser.add_argument("--mode", choices=["baseline", "e002", "e002b"], default="e002b")
    args = parser.parse_args()
    hits, plan = TicketSearch(load_documents()).search(args.query, args.mode)
    print(f"Mode: {args.mode}; normalized: {plan.query!r}")
    print(f"Additions: {plan.additions}; protected-name suppressions: {plan.suppressed}")
    for hit in hits:
        print(f"{hit.id:12} {hit.score:.4f}")


if __name__ == "__main__":
    main()

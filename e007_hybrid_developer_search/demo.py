import argparse

from lexical import load_documents
from search import HybridSearch
from semantic import MODEL, ModelEncoder, fixture_encoder


def main() -> None:
    parser = argparse.ArgumentParser(description="E007: hybrid developer-document search")
    parser.add_argument(
        "query", nargs="?", default="API calls return 429 when I send too much traffic"
    )
    parser.add_argument("--backend", choices=["model", "fixture"], default="model")
    parser.add_argument("--model", default=MODEL)
    args = parser.parse_args()
    documents = load_documents()
    encoder = fixture_encoder(documents) if args.backend == "fixture" else ModelEncoder(args.model)
    print(f"Encoder: {encoder.name}")
    hits, sources = HybridSearch(documents, encoder).search(args.query)
    print("Source rankings:", sources)
    for hit in hits:
        print(f"{hit.id:12} rrf={hit.score:.6f}")


if __name__ == "__main__":
    main()

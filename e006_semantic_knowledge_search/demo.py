import argparse

from lexical import BM25, load_documents
from semantic import MODEL, DenseSearch, ModelEncoder, fixture_encoder


def main() -> None:
    parser = argparse.ArgumentParser(description="E006: semantic help-center retrieval")
    parser.add_argument(
        "query", nargs="?", default="I forgot my credentials. How do I regain access?"
    )
    parser.add_argument("--backend", choices=["model", "fixture"], default="model")
    parser.add_argument("--model", default=MODEL)
    args = parser.parse_args()
    documents = load_documents()
    encoder = fixture_encoder(documents) if args.backend == "fixture" else ModelEncoder(args.model)
    print(f"Encoder: {encoder.name}")
    print("Lexical baseline:", [hit.id for hit in BM25(documents).search(args.query)])
    for hit in DenseSearch(documents, encoder).search(args.query):
        print(f"{hit.id:12} cosine={hit.score:.4f}")


if __name__ == "__main__":
    main()

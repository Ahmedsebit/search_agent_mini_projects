import argparse

from lexical import load_documents
from search import MODEL, FixtureScorer, ModelScorer, RerankedSearch


def main() -> None:
    parser = argparse.ArgumentParser(description="E008: candidate-limited policy reranking")
    parser.add_argument(
        "query", nargs="?", default="Can I claim hotel costs for a conference abroad?"
    )
    parser.add_argument("--backend", choices=["model", "fixture"], default="model")
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--depth", type=int, default=3)
    args = parser.parse_args()
    scorer = FixtureScorer() if args.backend == "fixture" else ModelScorer(args.model)
    print(f"Scorer: {scorer.name}")
    hits, candidates, model_scores = RerankedSearch(load_documents(), scorer, args.depth).search(
        args.query
    )
    print("Lexical candidates:", candidates)
    for hit in hits:
        print(f"{hit.id:15} lexical={hit.score:.4f} rerank={model_scores.get(hit.id, 'tail')}")


if __name__ == "__main__":
    main()

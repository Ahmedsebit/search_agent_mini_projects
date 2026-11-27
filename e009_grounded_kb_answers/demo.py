import argparse

from answers import Answer, ExtractiveAnswerer, Sentence
from judges import Judges
from lexical import BM25, load_documents


def main() -> None:
    parser = argparse.ArgumentParser(description="E009: cited KB answers and layered checks")
    parser.add_argument("query", nargs="?", default="latest password reset product:clouddesk")
    parser.add_argument("--planted", action="store_true")
    args = parser.parse_args()
    documents = load_documents()
    by_id = {doc.id: doc for doc in documents}
    retrieved = [by_id[hit.id] for hit in BM25(documents).search(args.query)]
    answer = ExtractiveAnswerer().answer(args.query, retrieved)
    decision = Judges().decide(args.query, answer, retrieved)
    print("Retrieved:", [doc.id for doc in retrieved])
    print("Decision:", decision.status)
    print("Answer:", decision.answer.text if decision.answer else "(withheld)")
    for check in decision.trace:
        print(f"  {check.id} {check.layer}: {'PASS' if check.passed else 'FAIL'} - {check.reason}")
    if args.planted and answer.sentences:
        first = answer.sentences[0]
        corruptions = {
            "fake citation": Answer((Sentence(first.text, ("missing",)),)),
            "foreign contact": Answer(
                answer.sentences
                + (Sentence("Contact outsider@example.test for help.", first.citations),)
            ),
            "secret pattern": Answer(
                answer.sentences + (Sentence("The api_key=DEMO_ONLY_NOT_REAL.", first.citations),)
            ),
            "unsupported claim": Answer(
                answer.sentences
                + (Sentence("Purple spaceships approve all refunds.", first.citations),)
            ),
        }
        for name, corrupted in corruptions.items():
            result = Judges().decide(args.query, corrupted, retrieved)
            failed = [check.id for check in result.trace if not check.passed]
            print(f"Planted {name}: {result.status}; failed checks: {failed}")


if __name__ == "__main__":
    main()

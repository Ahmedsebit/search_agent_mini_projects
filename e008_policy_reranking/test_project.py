import unittest

from lexical import Document, load_documents
from search import FixtureScorer, RerankedSearch


class RecordingScorer:
    name = "recording test double"

    def __init__(self):
        self.seen = []

    def score(self, query, documents):
        self.seen = [doc.id for doc in documents]
        return list(range(len(documents)))


class RerankingTests(unittest.TestCase):
    def test_rerank_preserves_candidates_and_tail(self):
        docs = [Document(str(i), "", "hotel") for i in range(5)]
        scorer = RecordingScorer()
        hits, original, _ = RerankedSearch(docs, scorer, depth=3).search("hotel", k=5)
        self.assertEqual(scorer.seen, original[:3])
        self.assertEqual([hit.id for hit in hits[:3]], list(reversed(original[:3])))
        self.assertEqual([hit.id for hit in hits[3:]], original[3:])
        self.assertEqual({hit.id for hit in hits}, set(original))

    def test_policy_fixture_and_no_candidate(self):
        search = RerankedSearch(load_documents(), FixtureScorer())
        hits, _, _ = search.search("Can I claim hotel costs for a conference abroad?")
        self.assertEqual(hits[0].id, "international")
        self.assertEqual(search.search("unmatchedword"), ([], [], {}))

    def test_invalid_scorer_output_is_an_error(self):
        scorer = RecordingScorer()
        scorer.score = lambda query, documents: [float("nan")]
        with self.assertRaises(ValueError):
            RerankedSearch(load_documents(), scorer).search("hotel")


if __name__ == "__main__":
    unittest.main()

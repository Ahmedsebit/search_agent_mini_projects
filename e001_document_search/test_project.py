import math
import unittest

from lexical import BM25, Document, load_documents, tokenize
from metrics import evaluate


class DocumentSearchTests(unittest.TestCase):
    def test_exact_term_score_and_repeated_query_terms(self):
        index = BM25([Document("a", "", "cache"), Document("b", "", "disk")])
        self.assertAlmostEqual(index.search("cache")[0].score, math.log(2))
        self.assertEqual(index.search("cache"), index.search("cache cache"))

    def test_rankings_and_no_match(self):
        index = BM25(load_documents())
        self.assertEqual(index.search("cache latency")[0].id, "cache")
        self.assertEqual(index.search("unmatchedword"), [])
        self.assertEqual(index.search(""), [])
        self.assertEqual(BM25([]).search("cache"), [])
        self.assertEqual(tokenize("Cache-LATENCY!"), ["cache", "latency"])

    def test_stable_ties_and_duplicate_ids(self):
        index = BM25([Document("b", "", "cache"), Document("a", "", "cache")])
        self.assertEqual([hit.id for hit in index.search("cache")], ["a", "b"])
        with self.assertRaises(ValueError):
            BM25([Document("a", "", "x"), Document("a", "", "y")])

    def test_metrics_and_invalid_rankings(self):
        result = evaluate(["a", "b"], {"a": 2}, k=2)
        self.assertEqual(result, {"precision": 0.5, "recall": 1.0, "mrr": 1.0, "ndcg": 1.0})
        self.assertEqual(evaluate([], {}, k=2)["ndcg"], 0)
        with self.assertRaises(ValueError):
            evaluate(["a", "a"], {"a": 1})
        with self.assertRaises(ValueError):
            BM25([]).search("cache", 0)


if __name__ == "__main__":
    unittest.main()

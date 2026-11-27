import unittest

from lexical import Document, load_documents
from semantic import DenseSearch, FixtureEncoder, fixture_encoder, unit_vector


class SemanticTests(unittest.TestCase):
    def test_exact_cosine_and_deterministic_ties(self):
        docs = [Document("b", "", "B"), Document("a", "", "A")]
        encoder = FixtureEncoder({"\nB": [2, 0], "\nA": [1, 0], "query": [7, 0]})
        hits = DenseSearch(docs, encoder).search("query")
        self.assertEqual([hit.id for hit in hits], ["a", "b"])
        self.assertAlmostEqual(hits[0].score, 1.0)

    def test_fixture_is_explicit_and_unknown_queries_fail(self):
        documents = load_documents()
        encoder = fixture_encoder(documents)
        search = DenseSearch(documents, encoder)
        self.assertEqual(
            search.search("I forgot my credentials. How do I regain access?")[0].id, "password"
        )
        self.assertIn("not a semantic model", encoder.name)
        with self.assertRaises(ValueError):
            search.search("an arbitrary new query")

    def test_invalid_vectors_are_rejected(self):
        for values in ([], [0.0, 0.0], [float("nan"), 1.0]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                unit_vector(values)
        docs = [Document("a", "", "A")]
        search = DenseSearch(docs, FixtureEncoder({"\nA": [1, 0], "q": [1]}))
        with self.assertRaises(ValueError):
            search.search("q")


if __name__ == "__main__":
    unittest.main()

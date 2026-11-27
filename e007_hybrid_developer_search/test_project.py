import unittest

from lexical import Hit, load_documents
from search import HybridSearch, rrf
from semantic import fixture_encoder


class HybridTests(unittest.TestCase):
    def test_fusion_uses_ranks_not_incomparable_scores(self):
        first = [Hit("a", 9000), Hit("b", 2)]
        second = [Hit("b", -3), Hit("c", -9)]
        fused = rrf([first, second])
        self.assertEqual(fused[0].id, "b")
        self.assertAlmostEqual(fused[0].score, 1 / 62 + 1 / 61)
        self.assertEqual({hit.id for hit in fused}, {"a", "b", "c"})
        self.assertEqual(rrf([[], []]), [])

    def test_real_pipeline_contract_with_an_explicit_fixture(self):
        documents = load_documents()
        search = HybridSearch(documents, fixture_encoder(documents))
        hits, sources = search.search("API calls return 429 when I send too much traffic")
        self.assertEqual(hits[0].id, "429")
        self.assertIn("429", sources["lexical"])
        self.assertEqual(len(hits), len({hit.id for hit in hits}))

    def test_duplicate_source_ids_and_bad_depth_fail(self):
        with self.assertRaises(ValueError):
            rrf([[Hit("a", 1), Hit("a", 2)]])
        documents = load_documents()
        with self.assertRaises(ValueError):
            HybridSearch(documents, fixture_encoder(documents), depth=0)


if __name__ == "__main__":
    unittest.main()

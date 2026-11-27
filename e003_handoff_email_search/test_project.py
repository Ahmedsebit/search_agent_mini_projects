import unittest

from lexical import load_documents
from search import HandoffSearch


class FieldAndTimeTests(unittest.TestCase):
    def setUp(self):
        self.search = HandoffSearch(load_documents())

    def test_explicit_sender_weights_the_correct_field(self):
        hits = self.search.search("Atlas handoff from Alice Morgan", field_aware=True)
        self.assertTrue(hits[0].id.startswith("alice"))
        scores = {hit.id: hit.score for hit in hits}
        self.assertGreater(scores["alice-new"], scores["bob"])

    def test_recency_breaks_equal_content_tie(self):
        hits = self.search.search("latest Atlas handoff", temporal=True)
        scores = {hit.id: hit.score for hit in hits}
        self.assertGreater(scores["alice-new"], scores["alice-old"])

    def test_no_temporal_cue_means_exact_invariance(self):
        self.assertEqual(
            self.search.search("Atlas handoff"), self.search.search("Atlas handoff", temporal=True)
        )
        self.assertEqual(
            self.search.search("Atlas handoff", field_aware=True),
            self.search.search("Atlas handoff", field_aware=True, temporal=True),
        )

    def test_bad_parameters_are_explicit(self):
        with self.assertRaises(ValueError):
            HandoffSearch(load_documents(), half_life_days=0)


if __name__ == "__main__":
    unittest.main()

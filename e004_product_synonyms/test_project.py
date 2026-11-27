import unittest

from lexical import load_documents
from search import ProductSearch, expand


class SynonymTests(unittest.TestCase):
    def test_expansion_recovers_customer_vocabulary(self):
        search = ProductSearch(load_documents())
        self.assertEqual(search.search("portable computer", enabled=False)[0], [])
        self.assertEqual(search.search("portable computer")[0][0].id, "laptop")

    def test_whole_words_and_untouched_queries(self):
        self.assertEqual(expand("notebookcase"), ("notebookcase", []))
        search = ProductSearch(load_documents())
        self.assertEqual(
            search.search("battery life", False)[0], search.search("battery life", True)[0]
        )

    def test_expansion_retains_original_terms_and_exposes_ambiguity(self):
        rewritten, pairs = expand("paper notebook")
        self.assertTrue(rewritten.startswith("paper notebook"))
        self.assertIn(("notebook", "laptop"), pairs)
        ids = {hit.id for hit in ProductSearch(load_documents()).search("paper notebook")[0]}
        self.assertEqual(ids, {"paper", "laptop"})


if __name__ == "__main__":
    unittest.main()

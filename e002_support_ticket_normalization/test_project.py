import unittest

from lexical import load_documents
from search import TicketSearch, normalize


class NormalizationTests(unittest.TestCase):
    def test_surface_forms_recover_a_missed_ticket(self):
        search = TicketSearch(load_documents())
        self.assertEqual(search.search("auth pasword", "baseline")[0], [])
        self.assertEqual(search.search("auth pasword")[0][0].id, "login")
        self.assertIn("timeout", normalize("svc time-out").query.split())

    def test_e002b_protects_full_name_but_not_unrelated_alias(self):
        naive = normalize("Sam Reed auth", protect_names=False)
        safe = normalize("Sam Reed auth")
        self.assertIn("samuel", naive.query.split())
        self.assertNotIn("samuel", safe.query.split())
        self.assertIn("authentication", safe.query.split())
        self.assertEqual(safe.suppressed, ("sam",))
        self.assertIn("samuel", normalize("Sam").query.split())

    def test_unrelated_queries_are_unchanged(self):
        search = TicketSearch(load_documents())
        self.assertEqual(
            search.search("portal layout", "baseline")[0],
            search.search("portal layout", "e002b")[0],
        )
        self.assertNotIn("authentication", normalize("author").query.split())


if __name__ == "__main__":
    unittest.main()

import unittest

from benchmark import audit_labels, silver_benchmark
from lexical import load_documents
from search import IncidentSearch, parse


class StructuredSearchTests(unittest.TestCase):
    def test_service_and_half_open_date_range(self):
        hits = IncidentSearch(load_documents()).search(
            "service:payments since:2026-03-01 before:2026-04-01 latency"
        )
        self.assertEqual([hit.id for hit in hits], ["p-mar"])

    def test_title_only_and_pure_filter_search(self):
        search = IncidentSearch(load_documents())
        self.assertEqual([h.id for h in search.search('title:"invoice outage"')], ["p-feb"])
        self.assertEqual([h.id for h in search.search("service:auth")], ["a-mar"])
        self.assertEqual(search.search("service:auth nonexistent"), [])

    def test_bad_filter_is_never_silently_ignored(self):
        for query in (
            "since:2026-02-30",
            "since:2026-04-01 before:2026-03-01",
            "owner:alice",
            "service:",
            "service:a service:b",
        ):
            with self.subTest(query=query), self.assertRaises(ValueError):
                parse(query)

    def test_silver_benchmark_and_blind_label_agreement(self):
        cases = silver_benchmark(load_documents())
        self.assertEqual(cases[0]["label_source"], "silver: exact service metadata")
        self.assertEqual(audit_labels([1, 0, 1, 0], [1, 0, 1, 0])["kappa"], 1.0)
        self.assertEqual(audit_labels([1, 0, 1, 0], [1, 1, 0, 0])["kappa"], 0.0)
        with self.assertRaises(ValueError):
            audit_labels([1], [1, 0])


if __name__ == "__main__":
    unittest.main()

import unittest

from answers import Answer, ExtractiveAnswerer, Sentence
from judges import Judges
from lexical import load_documents


class GroundedAnswerTests(unittest.TestCase):
    def setUp(self):
        self.docs = load_documents()
        self.query = "latest password reset product:clouddesk"
        self.answer = ExtractiveAnswerer().answer(self.query, self.docs)
        self.judges = Judges()

    def test_clean_extractive_answer_is_accepted(self):
        decision = self.judges.decide(self.query, self.answer, self.docs)
        self.assertEqual(decision.status, "ACCEPT")
        self.assertEqual(self.answer.sentences[0].citations, ("reset-new",))
        self.assertIn("[reset-new]", self.answer.text)

    def test_invalid_citation_stops_before_grounding(self):
        answer = Answer((Sentence("Reset your password.", ("missing",)),))
        decision = self.judges.decide(self.query, answer, self.docs)
        self.assertEqual(decision.status, "REJECT")
        self.assertEqual([check.id for check in decision.trace], ["S1"])
        self.assertIsNone(decision.answer)

    def test_foreign_contacts_and_secret_patterns_stop_safely(self):
        for text, expected in (
            ("Write to outsider@example.test.", "S2"),
            ("Use api_key=DEMO_ONLY_NOT_REAL.", "S3"),
        ):
            with self.subTest(text=text):
                bad = Answer(self.answer.sentences + (Sentence(text, ("reset-new",)),))
                decision = self.judges.decide(self.query, bad, self.docs)
                self.assertEqual(decision.status, "REJECT")
                self.assertEqual(decision.trace[-1].id, expected)

    def test_one_grounding_repair_discards_only_unsupported_sentence(self):
        bad = Answer(
            self.answer.sentences
            + (Sentence("Purple spaceships approve all refunds.", ("reset-new",)),)
        )
        decision = self.judges.decide(self.query, bad, self.docs)
        self.assertEqual(decision.status, "REPAIRED")
        self.assertEqual(decision.answer, self.answer)

    def test_wrong_product_and_stale_reference_are_revised(self):
        for doc_id, text, failed_id in (
            ("invoice-reset", "Reset your password from the InvoiceHub account page.", "U2"),
            ("reset-old", "Reset your password using the legacy recovery link.", "U3"),
        ):
            with self.subTest(doc_id=doc_id):
                decision = self.judges.decide(
                    self.query, Answer((Sentence(text, (doc_id,)),)), self.docs
                )
                self.assertEqual(decision.status, "REVISE")
                self.assertIn(failed_id, [check.id for check in decision.trace if not check.passed])

    def test_no_answer_is_not_a_success_shaped_fallback(self):
        answer = ExtractiveAnswerer().answer("unmatchedword", self.docs)
        self.assertEqual(answer.sentences, ())
        self.assertEqual(self.judges.decide("unmatchedword", answer, self.docs).status, "REJECT")


if __name__ == "__main__":
    unittest.main()

import unittest
from lesson4 import answer_question, validate_answer, select_sources
from lesson3 import VectorStore
from lesson2 import DOCUMENTS


class StructuredRAGTests(unittest.TestCase):
    def setUp(self):
        self.store = VectorStore(":memory:")
        self.store.index(DOCUMENTS)

    def tearDown(self):
        self.store.close()

    def test_retrieval_and_citations(self):
        result = answer_question(self.store, "reset password")
        self.assertEqual(result["source_ids"], [1, 2])
        self.assertEqual(result["status"], "evidence_found")

    def test_abstention(self):
        result = answer_question(self.store, "spaceship")
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertEqual(result["source_ids"], [])

    def test_fake_citation_rejected(self):
        with self.assertRaises(ValueError):
            answer_question(self.store, "password", lambda q, s: {
                "answer": "not verified", "source_ids": [999], "status": "evidence_found"
            })

    def test_wrong_type_rejected(self):
        with self.assertRaises(ValueError):
            validate_answer({"answer": "a", "source_ids": ["1"], "status": "evidence_found"}, [1])

    def test_missing_field_rejected(self):
        with self.assertRaises(ValueError):
            validate_answer({"answer": "a", "source_ids": [1]}, [1])

    def test_context_budget(self):
        self.assertEqual(select_sources([(1, "word " * 1000, 1)], "question"), [])


if __name__ == "__main__":
    unittest.main()

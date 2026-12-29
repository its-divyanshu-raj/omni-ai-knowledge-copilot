import unittest
from lesson2 import DOCUMENTS
from lesson3 import VectorStore
from lesson6 import evaluate


class EvalTests(unittest.TestCase):
    def setUp(self):
        self.store = VectorStore(":memory:")
        self.store.index(DOCUMENTS)

    def tearDown(self):
        self.store.close()

    def test_baseline(self):
        report = evaluate(self.store)
        self.assertEqual(report["total"], 11)
        self.assertEqual(report["passed"], 11)
        self.assertEqual(report["pass_rate"], 100.0)

    def test_detect_wrong_source(self):
        def bad_answer(question, sources):
            return {"answer": "Incorrect", "source_ids": [999],
                    "status": "evidence_found"}
        report = evaluate(self.store, generate=bad_answer)
        self.assertLess(report["pass_rate"], 100)
        self.assertFalse(report["cases"][0]["passed"])

    def test_detect_missing_tool_calls(self):
        report = evaluate(self.store, planner=lambda m, s: {"content": "No tools"})
        self.assertFalse(next(c for c in report["cases"] if c["case"] == "blocked ticket")["passed"])


if __name__ == "__main__":
    unittest.main()

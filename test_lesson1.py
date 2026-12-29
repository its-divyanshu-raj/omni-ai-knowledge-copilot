import unittest
from lesson1 import build_context, make_counter


class ContextBudgetTests(unittest.TestCase):
    def test_reserve_and_skip_larger_sources(self):
        count = make_counter()
        prompt, included, skipped = build_context(
            "Cite sources", "What is RAG?", ["short", "word " * 100, "useful"], 30, 5, count
        )
        self.assertLessEqual(count(prompt), 25)
        self.assertEqual(included, [1, 3])
        self.assertEqual(skipped, [2])

    def test_invalid_reserve(self):
        with self.assertRaises(ValueError):
            build_context("a", "b", [], 20, 20, make_counter())

    def test_prompt_too_large(self):
        with self.assertRaises(ValueError):
            build_context("word " * 100, "question", [], 20, 5, make_counter())


if __name__ == "__main__":
    unittest.main()

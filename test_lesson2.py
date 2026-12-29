import unittest
from lesson2 import DOCUMENTS, TextEmbedder, cosine, search


class VectorTests(unittest.TestCase):
    def test_shared_vocabulary(self):
        e = TextEmbedder(DOCUMENTS)
        self.assertEqual(len(e.embed("password")), len(e.embed("travel")))

    def test_cosine(self):
        self.assertAlmostEqual(cosine([2, 0], [3, 0]), 1)
        self.assertEqual(cosine([1, 0], [0, 1]), 0)
        self.assertEqual(cosine([0, 0], [1, 0]), 0)

    def test_ranking(self):
        hits = search("reset password", DOCUMENTS)
        self.assertEqual(len(hits), 2)
        self.assertTrue(all("password" in doc for _, doc in hits))

    def test_no_evidence(self):
        self.assertEqual(search("spaceship", DOCUMENTS), [])


if __name__ == "__main__":
    unittest.main()

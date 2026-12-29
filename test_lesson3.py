import tempfile
import unittest
from pathlib import Path
from lesson3 import VectorStore
from lesson2 import DOCUMENTS


class PersistentVectorTests(unittest.TestCase):
    def test_persistence_and_search(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.db"
            store = VectorStore(path)
            store.index(DOCUMENTS)
            store.close()
            reopened = VectorStore(path)
            try:
                results = reopened.search("reset password")
                self.assertEqual([doc[0] for doc in results], [1, 2])
                self.assertEqual(reopened.search("spaceship"), [])
            finally:
                reopened.close()

    def test_reindex_does_not_duplicate(self):
        store = VectorStore(":memory:")
        try:
            store.index(DOCUMENTS)
            store.index(DOCUMENTS)
            self.assertEqual(store.db.execute("SELECT count(*) FROM documents").fetchone()[0], 4)
        finally:
            store.close()

    def test_empty_store(self):
        store = VectorStore(":memory:")
        try:
            self.assertEqual(store.search("password"), [])
            with self.assertRaises(ValueError):
                store.index([])
        finally:
            store.close()


if __name__ == "__main__":
    unittest.main()

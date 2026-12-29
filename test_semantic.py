import unittest
from semantic_store import SemanticStore,validate_vectors
from app import Workspace
class SemanticTests(unittest.TestCase):
    def fake(self, texts, kind):
        self.calls.append((texts,kind))
        return [[1.,0.] if any(w in t.lower() for w in ("password","credentials")) else [0.,1.] for t in texts]
    def setUp(self): self.calls=[]
    def test_search(self):
        s=SemanticStore(":memory:",self.fake)
        try:
            s.index(["Reset your password.","Cafeteria hours."])
            self.assertEqual(s.search("Forgot my credentials")[0][:2],(1,"Reset your password."))
            self.assertEqual(s.vector_preview()["dimensions"],2)
            self.assertEqual([c[1] for c in self.calls],["search_document","search_query"])
        finally: s.close()
    def test_bad_vectors(self):
        for value in ([[0,0]], [[1,2],[3]], [[float("inf"),0]], [[True,1]]):
            with self.assertRaises(ValueError): validate_vectors(value,len(value))
    def test_reindex_and_state(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"workspace.db"
            w=Workspace(path)
            w.add("policy.txt","Employees may work remotely on Fridays.")
            w.store.close()
            w=Workspace(path,semantic=True,embedding_transport=self.fake)
            self.assertEqual(len(w.state()["documents"]),5)
            self.assertEqual(w.state()["embedding"]["dimensions"],2)
            w.store.close()
            self.calls.clear()
            w=Workspace(path,semantic=True,embedding_transport=self.fake)
            self.assertEqual(self.calls,[])
            w.store.close()
    def test_failure_preserves_previous_index(self):
        s=SemanticStore(":memory:",self.fake)
        try:
            s.index(["Reset your password."])
            s.transport=lambda a,b: [[0,0]]
            with self.assertRaises(ValueError):s.index(["New"])
            self.assertTrue(s.index_matches(["Reset your password."]))
        finally:s.close()
if __name__=="__main__":unittest.main()

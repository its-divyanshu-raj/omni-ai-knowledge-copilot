import tempfile
import unittest
from pathlib import Path
from app import Workspace
from guardrails import safe_document

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=Path(self.temp.name)/"test.db"
        self.w=Workspace(self.db)
    def tearDown(self):
        self.w.store.close()
        self.temp.cleanup()
    def test_query_and_citation(self):
        r=self.w.ask("reset password")
        self.assertEqual(set(r["result"]["source_ids"]),{1,2})
        self.assertTrue(all(s["name"] for s in r["sources"]))
        self.assertLessEqual(r["budget"]["input"],450)
    def test_upload_persists(self):
        self.w.add("Policy.md","Microscope reservations are made through the laboratory booking form.")
        reopened=Workspace(self.db)
        try:
            r=reopened.ask("microscope reservations")
            self.assertEqual(r["sources"][0]["name"],"Policy.md")
            self.assertIn("laboratory booking",r["result"]["answer"])
        finally: reopened.store.close()
    def test_preview_no_call(self):
        def forbidden(*a,**k): self.fail("Preview attempted external call")
        w=Workspace(":memory:",openai_model="example-model",api_key="not-a-real-key",openai_transport=forbidden)
        try:
            result=w.request_preview("reset password")
            self.assertFalse(result["network_call"])
            self.assertEqual(result["payload"]["model"],"example-model")
            self.assertNotIn("not-a-real-key",str(result))
            self.assertEqual(result["payload"]["text"]["format"]["type"],"json_schema")
            self.assertIsNone(w.request_preview("spaceship")["payload"])
        finally: w.store.close()
    def test_missing_evidence(self):
        self.assertEqual(self.w.ask("spaceship")["result"]["status"],"insufficient_evidence")
    def test_credential_input(self):
        with self.assertRaises(ValueError):
            self.w.add("secret.txt","api_key = fictional_example_secret123")
        with self.assertRaises(ValueError):
            self.w.ask("password = fictional_test_value")
    def test_bounds(self):
        with self.assertRaises(ValueError): self.w.ask("x"*1001)
        with self.assertRaises(ValueError): safe_document("../escape.txt","Example")
        with self.assertRaises(ValueError): self.w.add("large.txt","x"*24001)
    def test_agent_and_evals(self):
        self.assertEqual(len(self.w.agent("Why is ticket 105 blocked?")["trace"]),2)
        self.assertEqual(self.w.evals()["passed"],11)
        self.assertFalse(self.w.agent("Draft request for problem")["trace"][0]["result"]["sent"])

if __name__=="__main__": unittest.main()

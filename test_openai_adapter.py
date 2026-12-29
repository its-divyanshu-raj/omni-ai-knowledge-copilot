import json
import unittest
from app import Workspace
from openai_adapter import build_request, generate_openai, parse_response
from unittest.mock import Mock

class OpenAITests(unittest.TestCase):
    def setUp(self):
        self.sources=[{"id":1,"text":"Reset your password using the account portal."}]
        self.result={"answer":"Use the account portal.","source_ids":[1],"status":"evidence_found"}
    def response(self,result=None):
        return {"status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":json.dumps(result or self.result)}]}]}
    def test_payload(self):
        p=build_request("test-model","reset password",self.sources)
        self.assertFalse(p["store"])
        self.assertEqual(p["max_output_tokens"],512)
        self.assertTrue(p["text"]["format"]["strict"])
        self.assertEqual(json.loads(p["input"])["sources"],self.sources)
    def test_success(self):
        transport=Mock(return_value=self.response())
        self.assertEqual(generate_openai("reset password",self.sources,"test-model","mock-key",transport),self.result)
        transport.assert_called_once()
    def test_refusal(self):
        with self.assertRaises(ValueError):
            parse_response({"status":"completed","output":[{"type":"message","content":[{"type":"refusal"}]}]},[1])
    def test_incomplete(self):
        with self.assertRaises(ValueError):
            parse_response({"status":"incomplete","output":[]},[1])
    def test_fabricated_citation(self):
        with self.assertRaises(ValueError):
            parse_response(self.response({**self.result,"source_ids":[999]}),[1])
    def test_secret_in_source(self):
        with self.assertRaises(ValueError):
            build_request("test-model","password",[{"id":1,"text":"api_key = fictional_test_secret"}])
    def test_workspace_cloud_path(self):
        transport=Mock(return_value=self.response())
        w=Workspace(":memory:",openai_model="test-model",api_key="mock-key",openai_transport=transport)
        try:
            self.assertEqual(w.ask("reset password")["result"],self.result)
            self.assertEqual(transport.call_count,1)
            self.assertEqual(w.ask("spaceship")["result"]["status"],"insufficient_evidence")
            self.assertEqual(transport.call_count,1)
            self.assertEqual(w.evals()["passed"],11)
            self.assertEqual(transport.call_count,1)
        finally:
            w.store.close()

if __name__=="__main__": unittest.main()

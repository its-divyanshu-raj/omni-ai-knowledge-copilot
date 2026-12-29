import json
import unittest
from lesson4 import local_ollama, LocalModelOutputError
from live_evals import evaluate_case, PASSAGES

SOURCES = [{"id": 2, "text": "Staff may work from home Fridays with manager approval."}]
VALID = {"answer": "Yes, with manager approval.", "source_ids": [2], "status": "evidence_found"}

def response(result):
    return {"message": {"content": json.dumps(result)}}

class LocalModelOutputTests(unittest.TestCase):
    def test_valid_first_attempt(self):
        calls = []
        def transport(payload):
            calls.append(payload)
            return response(VALID)
        self.assertEqual(local_ollama("Remote Friday?", SOURCES, "qwen3:1.7b", transport=transport), VALID)
        self.assertEqual(len(calls), 1)
        self.assertFalse(calls[0]["think"])
        self.assertEqual(calls[0]["options"]["num_predict"], 512)

    def test_empty_response_retries_without_changing_evidence(self):
        calls = []
        def transport(payload):
            calls.append(payload)
            return {"message": {"content": "", "thinking": "not an answer"}} if len(calls) == 1 else response(VALID)
        self.assertEqual(local_ollama("Remote Friday?", SOURCES, "qwen3:1.7b", transport=transport), VALID)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["messages"][1], calls[1]["messages"][1])
        self.assertEqual(calls[1]["options"]["num_predict"], 2048)
        self.assertTrue(calls[1]["think"])

    def test_invalid_citation_fails_even_after_retry(self):
        calls = []
        def transport(payload):
            calls.append(payload)
            return response({**VALID, "source_ids": [999]})
        with self.assertRaises(LocalModelOutputError):
            local_ollama("Remote Friday?", SOURCES, "qwen3:1.7b", transport=transport)
        self.assertEqual(len(calls), 2)

    def test_error_keeps_retrieval_and_latency(self):
        class Store:
            def search(self, question, k):
                return [(2, PASSAGES[1], 0.9)]
        def fail(q,s):
            raise LocalModelOutputError("Invalid output")
        result = evaluate_case(Store(), "paraphrase", fail)
        self.assertFalse(result["passed"])
        self.assertEqual(result["retrieved"], [2])
        self.assertIn("error", result)
        self.assertGreaterEqual(result["elapsed_ms"], 0)


    def test_abstention_with_invalid_source_retries(self):
        calls = []
        abstain = {"answer": "Insufficient evidence", "source_ids": [], "status": "insufficient_evidence"}
        def transport(payload):
            calls.append(payload)
            return response({**abstain, "source_ids": [2]}) if len(calls) == 1 else response(abstain)
        self.assertEqual(local_ollama("CEO bonus?", SOURCES, "qwen3:1.7b", transport=transport), abstain)
        self.assertTrue(calls[1]["think"])
        self.assertIn("source_ids []", calls[1]["messages"][0]["content"])

    def test_reasoning_retry_still_rejects_invalid_status(self):
        def transport(payload):
            return response({**VALID, "status": "invalid"})
        with self.assertRaises(LocalModelOutputError):
            local_ollama("Remote Friday?", SOURCES, "qwen3:1.7b", transport=transport)

    def test_non_qwen_omits_think(self):
        def transport(payload):
            self.assertNotIn("think", payload)
            return response(VALID)
        self.assertEqual(local_ollama("Remote Friday?", SOURCES, "other:local", transport=transport), VALID)

if __name__ == "__main__":
    unittest.main()

import unittest
from lesson2 import DOCUMENTS
from lesson3 import VectorStore
from lesson5 import execute_tool, run_agent, tool_call


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.store = VectorStore(":memory:")
        self.store.index(DOCUMENTS)

    def tearDown(self):
        self.store.close()

    def test_tool_sequence(self):
        result = run_agent(self.store, "Why is ticket 105 blocked?")
        self.assertEqual([t["tool"] for t in result["trace"]],
                         ["get_ticket_status", "search_documents"])
        self.assertEqual(result["trace"][0]["result"]["status"], "blocked")
        self.assertTrue(result["trace"][1]["result"])

    def test_resolved_ticket_does_not_search(self):
        result = run_agent(self.store, "Status of ticket 106")
        self.assertEqual(len(result["trace"]), 1)

    def test_draft_only(self):
        result = run_agent(self.store, "Draft request for password reset")
        self.assertFalse(result["trace"][0]["result"]["sent"])

    def test_unknown_tool(self):
        with self.assertRaises(ValueError):
            execute_tool(self.store, "send_email", {"text": "hello"})

    def test_invalid_arguments(self):
        with self.assertRaises(ValueError):
            execute_tool(self.store, "get_ticket_status", {"ticket_id": True})

    def test_bounded_loop(self):
        planner = lambda messages, schemas: tool_call("search_documents", {"query": "password"})
        result = run_agent(self.store, "find password", planner, max_steps=2)
        self.assertEqual(result["status"], "stopped")
        self.assertEqual(len(result["trace"]), 2)


if __name__ == "__main__":
    unittest.main()

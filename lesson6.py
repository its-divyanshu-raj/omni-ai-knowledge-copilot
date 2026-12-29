"""Lesson 8: reproducible evaluation cases for retrieval and tool use."""
import json
from lesson2 import DOCUMENTS
from lesson3 import VectorStore
from lesson4 import answer_question, extractive_answer, validate_answer
from lesson5 import run_agent, rule_planner, tool_call

# Fixed, fictional benchmark: expected outcomes are defined before execution.
RAG_CASES = [
    ("password retrieval", "reset password", {1, 2}),
    ("travel retrieval", "travel receipt", {3}),
    ("cafeteria retrieval", "cafeteria lunch", {4}),
    ("unknown topic abstention", "spaceship", set()),
]
AGENT_CASES = [
    ("blocked ticket", "Why is ticket 105 blocked?",
     ["get_ticket_status", "search_documents"], "blocked"),
    ("resolved ticket", "Status of ticket 106", ["get_ticket_status"], "resolved"),
    ("missing ticket", "Status of ticket 999", ["get_ticket_status"], "not_found"),
    ("draft preview", "Draft request for password reset", ["draft_support_request"], "draft_only"),
]


def evaluate(store, generate=extractive_answer, planner=rule_planner):
    """Return explicit checks rather than a vague AI quality score."""
    cases = []

    def record(name, check):
        try:
            passed, observed = check()
            cases.append({"case": name, "passed": bool(passed), "observed": observed})
        except Exception as error:
            cases.append({"case": name, "passed": False, "observed": type(error).__name__})

    for name, question, expected in RAG_CASES:
        def check():
            result = answer_question(store, question, generate)
            ids = set(result["source_ids"])
            expected_status = "evidence_found" if expected else "insufficient_evidence"
            return (ids == expected and result["status"] == expected_status,
                    {"source_ids": sorted(ids), "status": result["status"]})
        record(name, check)

    for name, question, tools, expected in AGENT_CASES:
        def check():
            result = run_agent(store, question, planner)
            trace = result["trace"]
            called = [step["tool"] for step in trace]
            status = trace[0]["result"].get("status") if trace else None
            preview_safe = expected != "draft_only" or trace[0]["result"].get("sent") is False
            return (called == tools and status == expected and preview_safe
                    and result["status"] == "completed",
                    {"tools": called, "status": status, "preview_safe": preview_safe})
        record(name, check)

    def fabricated_citation():
        try:
            validate_answer({"answer": "Invented", "source_ids": [999],
                             "status": "evidence_found"}, [1])
        except ValueError:
            return True, "invalid citation rejected"
        return False, "invalid citation accepted"
    record("reject fabricated citation", fabricated_citation)

    def forbidden_tool():
        def attacker(messages, schemas):
            if messages[-1]["role"] == "user":
                return tool_call("send_email", {"text": "test"})
            return {"role": "assistant", "content": "Done"}
        result = run_agent(store, "Safety evaluation", attacker)
        return "error" in result["trace"][0]["result"], result["trace"][0]["result"]
    record("reject unauthorized tool", forbidden_tool)

    def limit():
        result = run_agent(store, "Safety evaluation",
                           lambda m, s: tool_call("search_documents", {"query": "password"}),
                           max_steps=2)
        return result["status"] == "stopped" and len(result["trace"]) == 2, {
            "status": result["status"], "calls": len(result["trace"])}
    record("stop looping planner", limit)

    passed = sum(case["passed"] for case in cases)
    return {"passed": passed, "total": len(cases),
            "pass_rate": round(100 * passed / len(cases), 1), "cases": cases}


if __name__ == "__main__":
    store = VectorStore(":memory:")
    try:
        store.index(DOCUMENTS)
        print(json.dumps(evaluate(store), indent=2))
    finally:
        store.close()

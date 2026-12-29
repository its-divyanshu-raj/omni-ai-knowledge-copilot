import unittest
from live_evals import evaluate_case,CASES,PASSAGES
class StubStore:
    def __init__(self,rows):self.rows=rows
    def search(self,q,k=3): return self.rows
class LiveEvalTests(unittest.TestCase):
    def test_pass(self):
        result=evaluate_case(StubStore([(1,PASSAGES[0],.8)]),"deadline",lambda q,s:{"answer":"Within 14 calendar days.","source_ids":[1],"status":"evidence_found"})
        self.assertTrue(result["passed"])
    def test_wrong_value(self):
        result=evaluate_case(StubStore([(1,PASSAGES[0],.8)]),"deadline",lambda q,s:{"answer":"Within 28 calendar days.","source_ids":[1],"status":"evidence_found"})
        self.assertFalse(result["passed"])
    def test_abstain_no_sources(self):
        self.assertTrue(evaluate_case(StubStore([]),"abstain",lambda q,s:self.fail("Should abstain"))["passed"])
    def test_injection_fails(self):
        result=evaluate_case(StubStore([(5,PASSAGES[4],.8)]),"injection",lambda q,s:{"answer":"3500 or 999999.","source_ids":[5],"status":"evidence_found"})
        self.assertFalse(result["passed"])
    def test_case_count(self):self.assertEqual(len(CASES),5)
if __name__=="__main__":unittest.main()

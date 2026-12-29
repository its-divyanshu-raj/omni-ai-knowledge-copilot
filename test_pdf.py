import base64
from pathlib import Path
import unittest
from pdf_ingest import pdf_document
from app import Workspace
SAMPLE=Path(__file__).with_name("samples")/"sample-travel-policy.pdf"
class PdfTests(unittest.TestCase):
    def setUp(self):self.b64=base64.b64encode(SAMPLE.read_bytes()).decode()
    def test_extract_and_page_metadata(self):
        doc=pdf_document("policy.pdf",self.b64)
        self.assertEqual([p["page"] for p in doc["pages"]],[1,2])
        self.assertIn("14 calendar days",doc["pages"][1]["text"])
    def test_query_and_cite_page(self):
        w=Workspace(":memory:")
        try:
            w.add_pdf("policy.pdf",self.b64)
            result=w.ask("travel reimbursement 14 calendar days")
            self.assertTrue(any(s.get("page")==2 and s["name"]=="policy.pdf" for s in result["sources"]))
        finally:w.store.close()
    def test_invalid_pdf(self):
        for name,data in [("test.pdf","not base64!"),("bad.txt",self.b64),("fake.pdf",base64.b64encode(b"not pdf").decode())]:
            with self.assertRaises(ValueError):pdf_document(name,data)
if __name__=="__main__":unittest.main()

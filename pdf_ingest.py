"""Bounded text extraction for locally supplied, text-based PDFs."""
import base64
import binascii
import json
from pathlib import Path
import subprocess
import sys
from guardrails import safe_document, safe_text, MAX_FILE

MAX_PDF_BYTES=2_000_000
MAX_PAGES=30

def pdf_document(name,encoded):
    # Require explicit file extension and exact base64.
    if not isinstance(name,str) or not name.lower().endswith(".pdf"): raise ValueError("Choose a PDF file.")
    safe_document(name,"placeholder")
    if not isinstance(encoded,str) or len(encoded)>((MAX_PDF_BYTES+2)//3)*4:
        raise ValueError("PDF exceeds the 2 MB limit.")
    try: raw=base64.b64decode(encoded,validate=True)
    except (ValueError,binascii.Error): raise ValueError("Invalid PDF upload.") from None
    if not raw.startswith(b"%PDF-") or len(raw)>MAX_PDF_BYTES: raise ValueError("Invalid or oversized PDF.")
    try:
        proc=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--extract"],
            input=raw,capture_output=True,timeout=25,check=False)
    except subprocess.TimeoutExpired: raise ValueError("PDF extraction timed out.") from None
    if proc.returncode:
        # Do not display document content or third-party parser errors.
        if proc.returncode==3: raise ValueError("Install PDF support using Start Local AI.command.")
        raise ValueError("Cannot extract PDF. Use an unencrypted, text-based PDF up to 30 pages.")
    try: pages=json.loads(proc.stdout)
    except (ValueError,UnicodeError): raise ValueError("PDF extraction failed.") from None
    if not isinstance(pages,list) or not pages: raise ValueError("No extractable text. Image-only/scanned PDFs need OCR.")
    validated=[{"page":p["page"],"text":safe_text(p["text"],MAX_FILE,"PDF page text")} for p in pages]
    combined="\n".join(p["text"] for p in validated)
    doc=safe_document(name,combined)
    doc["pages"]=validated
    return doc

def extract(raw):
    from io import BytesIO
    from pypdf import PdfReader
    reader=PdfReader(BytesIO(raw),strict=False)
    if reader.is_encrypted or not 1<=len(reader.pages)<=MAX_PAGES: raise ValueError("Unsupported PDF.")
    pages=[]; total=0
    for n,p in enumerate(reader.pages,1):
        text=(p.extract_text() or "").strip()
        if not text: continue
        total+=len(text)+1
        if total>MAX_FILE: raise ValueError("Extracted text exceeds limit.")
        pages.append({"page":n,"text":text})
    return pages

if __name__=="__main__":
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU,(20,20))
        if sys.platform.startswith("linux"):
            resource.setrlimit(resource.RLIMIT_AS,(512*1024*1024,512*1024*1024))
    except (ImportError,OSError,ValueError): pass
    try:
        raw=sys.stdin.buffer.read(MAX_PDF_BYTES+1)
        if len(raw)>MAX_PDF_BYTES: sys.exit(2)
        print(json.dumps(extract(raw),ensure_ascii=False))
    except ImportError: sys.exit(3)
    except Exception: sys.exit(2)

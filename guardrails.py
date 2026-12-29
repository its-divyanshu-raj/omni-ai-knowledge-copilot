"""Small, explicit safeguards for a local learning application."""
import re

MAX_QUESTION = 1000
MAX_FILE = 24000
MAX_TOTAL = 60000
MAX_FILES = 12
PATTERNS = [
    re.compile(r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----"),
    re.compile(r"\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AIza[A-Za-z0-9_-]{30,}|AKIA[A-Z0-9]{16})\b"),
    re.compile(r"(?im)\b(?:password|api[_ -]?key|secret[_ -]?key|access[_ -]?token)\s*[:=]\s*['\"]?[^\s'\"]{8,}"),
]

def safe_text(text, cap, label):
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"{label} must be nonempty text.")
    if len(text) > cap:
        raise ValueError(f"{label} exceeds {cap:,} characters.")
    if any(p.search(text) for p in PATTERNS):
        raise ValueError(f"{label} may contain a credential. Remove it and retry.")
    if "\x00" in text:
        raise ValueError(f"{label} must be plain text.")
    return text.strip()

def safe_question(question):
    return safe_text(question, MAX_QUESTION, "Question")

def safe_document(name, content):
    name = safe_text(name, 120, "File name")
    if any(c in name for c in "/\\") or name in (".", ".."):
        raise ValueError("Use a file name without directory paths.")
    return {"name": name, "text": safe_text(content, MAX_FILE, "Document")}

def chunk_documents(documents, words_per_chunk=75):
    chunks, names = [], []
    for doc in documents:
        sections=doc.get("pages") or [{"text":doc["text"]}]
        for section in sections:
            words=section["text"].split()
            for i in range(0,len(words),words_per_chunk):
                chunks.append(" ".join(words[i:i+words_per_chunk]))
                meta={"name":doc["name"],"part":i//words_per_chunk+1}
                if "page" in section: meta["page"]=section["page"]
                names.append(meta)
    return chunks,names

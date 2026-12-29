"""Local Nomic semantic embeddings and persistent exact cosine retrieval."""
import json
import math
import urllib.request
from lesson3 import VectorStore
from lesson2 import cosine

MODEL = "nomic-embed-text:v1.5"
# Tag latest is equivalent to v1.5 in Ollama's model registry.
MODEL_ALIAS = "nomic-embed-text"
SIGNATURE = "nomic-embed-text:v1.5/search-prefix/v1"
MIN_SCORE = 0.45  # teaching threshold; calibrate on a held-out dataset

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def request_embeddings(texts, kind):
    if kind not in ("search_document","search_query"):
        raise ValueError("Invalid embedding task.")
    payload = {"model":MODEL_ALIAS,"input":[kind+": "+t for t in texts],"truncate":False,"keep_alive":0}
    req=urllib.request.Request("http://127.0.0.1:11434/api/embed",
        data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect).open(req,timeout=180) as response:
            raw=response.read(5_000_001)
        if len(raw)>5_000_000: raise ValueError("Embedding response too large.")
        return json.loads(raw)["embeddings"]
    except (OSError,KeyError,json.JSONDecodeError) as exc:
        raise RuntimeError("Local embeddings unavailable. Check Ollama and nomic-embed-text.") from exc

def validate_vectors(vectors,count,dimension=None):
    if not isinstance(vectors,list) or len(vectors)!=count:
        raise ValueError("Embedding count mismatch.")
    result=[]
    for v in vectors:
        if not isinstance(v,list) or not 1<=len(v)<=4096 or (dimension is not None and len(v)!=dimension):
            raise ValueError("Embedding dimension mismatch.")
        if any(type(x) not in (int,float) or not math.isfinite(x) for x in v):
            raise ValueError("Embedding contains invalid values.")
        norm=math.sqrt(sum(x*x for x in v))
        if norm<=0 or not math.isfinite(norm): raise ValueError("Invalid embedding norm.")
        dimension=len(v)
        result.append([x/norm for x in v])
    return result

class SemanticStore(VectorStore):
    """Keeps dense embeddings in a separate table; retains the lexical index."""
    def __init__(self,path,transport=request_embeddings):
        super().__init__(path)
        self.transport=transport
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS semantic_vectors (id INTEGER PRIMARY KEY, chunk TEXT NOT NULL, vector TEXT NOT NULL)")
    def snapshot(self):
        row=self.db.execute("SELECT value FROM index_metadata WHERE key='semantic_signature'").fetchone()
        if not row: return {}
        meta=json.loads(row[0])
        return meta if meta.get("signature")==SIGNATURE else {}
    def index_matches(self,documents):
        return bool(self.snapshot()) and documents==[r[0] for r in self.db.execute("SELECT chunk FROM semantic_vectors ORDER BY id")]
    def index(self,documents,metadata=None):
        if not documents: raise ValueError("Provide at least one document.")
        vectors=[]
        dimension=None
        for i in range(0,len(documents),16):
            batch=documents[i:i+16]
            current=validate_vectors(self.transport(batch,"search_document"),len(batch),dimension)
            dimension=len(current[0])
            vectors.extend(current)
        # Compute all vectors before writing; a generation failure never overwrites source data.
        super().index(documents,metadata=metadata)
        with self.db:
            self.db.execute("DELETE FROM semantic_vectors")
            self.db.executemany("INSERT INTO semantic_vectors VALUES (?,?,?)",
                [(i,d,json.dumps(v)) for i,(d,v) in enumerate(zip(documents,vectors),1)])
            self.db.execute("INSERT OR REPLACE INTO index_metadata VALUES(?,?)",
                ("semantic_signature",json.dumps({"signature":SIGNATURE,"dimension":dimension})))
    def search(self,query,k=2):
        if k<1: raise ValueError("k must be positive.")
        meta=self.snapshot()
        if not meta: return []
        q=validate_vectors(self.transport([query],"search_query"),1,meta["dimension"])[0]
        rows=[]
        for idx,chunk,raw in self.db.execute("SELECT id,chunk,vector FROM semantic_vectors ORDER BY id"):
            v=json.loads(raw)
            if len(v)!=len(q): raise ValueError("Stored embedding dimension mismatch.")
            score=cosine(v,q)
            if score>=MIN_SCORE: rows.append((idx,chunk,score))
        return sorted(rows,key=lambda r:(-r[2],r[0]))[:k]
    def vector_preview(self):
        row=self.db.execute("SELECT vector FROM semantic_vectors ORDER BY id LIMIT 1").fetchone()
        if not row: return None
        vector=json.loads(row[0])
        return {"dimensions":len(vector),"first_values":[round(v,5) for v in vector[:12]],"model":MODEL}

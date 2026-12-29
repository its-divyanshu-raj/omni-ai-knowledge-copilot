"""OMNI AI Knowledge Copilot. Local HTTP server; no cloud services."""
import argparse
import getpass
import json
import os
import threading
import webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from lesson1 import make_counter
from lesson2 import DOCUMENTS
from lesson3 import VectorStore
from semantic_store import SemanticStore, MODEL
from pdf_ingest import pdf_document
from live_evals import CASES,run_local_case
from lesson4 import SYSTEM, ANSWER_SCHEMA, select_sources, validate_answer, insufficient, extractive_answer, local_ollama
from lesson5 import run_agent, rule_planner, ollama_planner
from lesson6 import evaluate
from openai_adapter import generate_openai, build_request
from guardrails import safe_question, safe_document, chunk_documents, MAX_TOTAL, MAX_FILES

DEMO = [{"name": n, "text": d} for n, d in zip(
    ["Account access", "IT support escalation", "Travel expenses", "Office cafeteria"], DOCUMENTS)]
WEB = Path(__file__).with_name("web")
WINDOW, RESERVE = 600, 150
MAX_BODY = 300000

class Workspace:
    def __init__(self, path, model=None, openai_model=None, api_key=None, openai_transport=None, semantic=False, embedding_transport=None):
        self.semantic = semantic
        self.store = SemanticStore(path, **({"transport":embedding_transport} if embedding_transport else {})) if semantic else VectorStore(path)
        self.model = model
        self.openai_model = openai_model
        self.api_key = api_key
        self.openai_transport = openai_transport
        row = self.store.db.execute(
            "SELECT value FROM index_metadata WHERE key='workspace'").fetchone()
        if row:
            self.data = json.loads(row[0])
            if semantic:
                chunks,_=chunk_documents(self.data["documents"])
                if not self.store.index_matches(chunks): self.replace(self.data["documents"])
        else:
            self.replace(DEMO)
    def replace(self, documents):
        chunks, names = chunk_documents(documents)
        data = {"documents": documents, "sources": names}
        self.store.index(chunks, metadata=data)
        self.data = data
    def add(self, name, content):
        doc = safe_document(name, content)
        return self.add_document(doc)
    def add_pdf(self,name,encoded):
        return self.add_document(pdf_document(name,encoded))
    def add_document(self,doc):
        docs = self.data["documents"] + [doc]
        if len(docs) > MAX_FILES or sum(len(d["text"]) for d in docs) > MAX_TOTAL:
            raise ValueError("Workspace limit reached (12 documents / 60,000 characters).")
        self.replace(docs)
        return self.state()
    def state(self):
        return {"documents": [{"name":d["name"],"characters":len(d["text"])}
                              for d in self.data["documents"]],
                "chunks":len(self.data["sources"]), "embedding":self.store.vector_preview() if self.semantic else None, "retrieval":"Nomic semantic cosine" if self.semantic else "TF-IDF lexical", "mode":("OpenAI cloud: "+self.openai_model if self.openai_model else ("local model: "+self.model if self.model else "offline extractive + rules"))}
    def retrieve(self, question):
        question = safe_question(question)
        rows = self.store.search(question, k=3)
        return question, rows, select_sources(rows, question, WINDOW, RESERVE)
    def request_preview(self, question):
        question, rows, chosen = self.retrieve(question)
        return {"network_call": False, "endpoint": "https://api.openai.com/v1/responses",
                "payload": build_request(self.openai_model or "YOUR_MODEL_ID", question, chosen) if chosen else None,
                "selected_sources": [{"id":s["id"],"name":self.data["sources"][s["id"]-1]["name"]} for s in chosen],
                "note": "Preview only. No API key, external request or usage charge."}
    def ask(self, question):
        question, rows, chosen = self.retrieve(question)
        result = insufficient()
        if chosen:
            if self.openai_model:
                kwargs = {"transport": self.openai_transport} if self.openai_transport else {}
                generator = lambda q,s: generate_openai(q,s,self.openai_model,self.api_key,**kwargs)
            else:
                generator = (lambda q,s: local_ollama(q,s,self.model)) if self.model else extractive_answer
            result = validate_answer(generator(question, chosen), [s["id"] for s in chosen])
        count = make_counter()
        used = count(SYSTEM + json.dumps({"question":question,"sources":chosen},ensure_ascii=False) + json.dumps(ANSWER_SCHEMA))
        selected = {s["id"] for s in chosen}
        sources = [{"id":i,"text":t,"score":round(score,3),
                    **self.data["sources"][i-1],"selected":i in selected}
                   for i,t,score in rows]
        return {"result":result,"sources":sources,
                "budget":{"question":count(question),"input":used,"window":WINDOW,
                          "reserved":RESERVE,"estimated":True},
                "trace":[{"stage":"Tokenize","detail":f"{count(question)} estimated question units"},
                         {"stage":"Embed + retrieve","detail":f"{len(rows)} matching "+("semantic" if self.semantic else "lexical")+" vector passages"},
                         {"stage":"Augment","detail":f"{len(chosen)} passages within input budget"},
                         {"stage":"Generate + validate","detail":result["status"]}]}
    def agent(self, question):
        question = safe_question(question)
        return run_agent(self.store,question,ollama_planner(self.model) if self.model else rule_planner)
    def live_cases(self):
        return {"enabled":bool(self.model and self.semantic),"cases":[{"id":c["id"],"label":c["label"]} for c in CASES]}
    def live_eval(self,case_id):
        if not self.model or not self.semantic:raise ValueError("Start OMNI in local semantic mode to run live evaluations.")
        return run_local_case(self.model,case_id)
    def evals(self):
        test_store=VectorStore(":memory:")
        try:
            test_store.index(DOCUMENTS)
            return evaluate(test_store)
        finally:
            test_store.close()

def handler_for(workspace, port):
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    allowed_origins = {f"http://{h}" for h in allowed_hosts}
    class Handler(BaseHTTPRequestHandler):
        def respond(self,data,status=200,content_type="application/json"):
            payload = json.dumps(data,ensure_ascii=False).encode() if content_type=="application/json" else data
            self.send_response(status)
            self.send_header("Content-Type",content_type)
            self.send_header("Content-Length",str(len(payload)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers()
            self.wfile.write(payload)
        def authorized(self):
            # Refuse cross-site requests and DNS rebinding; local single-user app.
            return self.headers.get("Host") in allowed_hosts and self.headers.get("Origin") in (None,*allowed_origins)
        def do_GET(self):
            if not self.authorized(): return self.respond({"error":"Local access only"},403)
            if self.path=="/api/state": return self.respond(workspace.state())
            if self.path=="/api/evals": return self.respond(workspace.evals())
            if self.path=="/api/live-cases": return self.respond(workspace.live_cases())
            assets={"/":("index.html","text/html; charset=utf-8"),"/app.js":("app.js","text/javascript; charset=utf-8"),"/style.css":("style.css","text/css; charset=utf-8")}
            if self.path in assets:
                name,ctype=assets[self.path]
                return self.respond((WEB/name).read_bytes(),content_type=ctype)
            self.respond({"error":"Not found"},404)
        def do_POST(self):
            if not self.authorized(): return self.respond({"error":"Local access only"},403)
            try:
                size=int(self.headers.get("Content-Length","0"))
                if not 0<size<=(2_700_000 if self.path=="/api/pdf" else MAX_BODY) or self.headers.get_content_type()!="application/json":
                    return self.respond({"error":"Use a bounded JSON request"},400)
                body=json.loads(self.rfile.read(size))
                if not isinstance(body,dict): raise ValueError("Expected an object.")
                if self.path=="/api/preview": data=workspace.request_preview(body.get("question"))
                elif self.path=="/api/ask":
                    if workspace.openai_model and body.get("confirm_cloud") is not True:
                        return self.respond({"error":"Confirm this individual cloud request first."},403)
                    data=workspace.ask(body.get("question"))
                elif self.path=="/api/agent": data=workspace.agent(body.get("question"))
                elif self.path=="/api/upload": data=workspace.add(body.get("name"),body.get("text"))
                elif self.path=="/api/pdf": data=workspace.add_pdf(body.get("name"),body.get("base64"))
                elif self.path=="/api/live-eval": data=workspace.live_eval(body.get("case_id"))
                else: return self.respond({"error":"Not found"},404)
                self.respond(data)
            except (ValueError,TypeError) as e:
                self.respond({"error":str(e)},400)
            except Exception:
                self.respond({"error":"Operation failed. Check the configured model connection, key, quota or billing."},500)
        def log_message(self,fmt,*args):
            print(self.command,self.path) # never log question or file contents
    return Handler

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--db",default="workspace.db")
    parser.add_argument("--semantic",action="store_true",help="Use local Nomic embeddings (requires ollama pull nomic-embed-text)")
    parser.add_argument("--open-browser",action="store_true",help="Open your default browser once the local server is bound")
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument("--local-model",help="Optional model already installed in local Ollama")
    modes.add_argument("--openai-model",help="Explicitly use the OpenAI cloud API for RAG responses")
    parser.add_argument("--allow-cloud-requests",action="store_true",help="Allow selected document passages to be sent to OpenAI and permit API charges")
    args=parser.parse_args()
    if args.local_model and (":cloud" in args.local_model.lower() or args.local_model.lower().endswith("-cloud")):
        parser.error("Use an installed local model.")
    if args.openai_model and not args.allow_cloud_requests:
        parser.error("OpenAI mode requires --allow-cloud-requests. Selected passages leave your device; requests may cost money.")
    key=None
    if args.openai_model:
        key=os.environ.get("OPENAI_API_KEY") or getpass.getpass("OpenAI API key (hidden): ")
        if not key: parser.error("An API key is required.")
    workspace=Workspace(args.db,args.local_model,args.openai_model,key,semantic=args.semantic)
    server=HTTPServer(("127.0.0.1",args.port),handler_for(workspace,args.port))
    print(f"OMNI AI running at http://127.0.0.1:{args.port}",flush=True)
    if args.open_browser:
        threading.Timer(0.3,lambda: webbrowser.open(f"http://127.0.0.1:{args.port}")).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close(); workspace.store.close()

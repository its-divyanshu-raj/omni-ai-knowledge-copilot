"""Exercise the real local HTTP server in an isolated workspace."""
import json
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error
from pathlib import Path

def main():
    base="http://127.0.0.1:8767"
    def get(path):
        return urllib.request.urlopen(base+path,timeout=5).read()
    def post(path,data,headers=None):
        r=urllib.request.Request(base+path,data=json.dumps(data).encode(),headers={"Content-Type":"application/json",**(headers or {})})
        return json.load(urllib.request.urlopen(r,timeout=5))
    with tempfile.TemporaryDirectory() as temp:
        proc=subprocess.Popen([sys.executable,"app.py","--port","8767","--db",str(Path(temp)/"test.db")],stdout=subprocess.DEVNULL)
        try:
            for i in range(50):
                try:
                    get("/api/state")
                    break
                except OSError: time.sleep(.1)
            else: raise RuntimeError("Server failed to start")
            assert b"Knowledge Copilot" in get("/")
            assert b"function inspect" in get("/app.js")
            assert b"--accent" in get("/style.css")
            assert json.loads(get("/api/state"))["chunks"]==4
            preview=post("/api/preview",{"question":"reset password"})
            assert preview["network_call"] is False and preview["payload"]["store"] is False
            result=post("/api/ask",{"question":"reset password"})
            assert result["result"]["source_ids"]==[1,2]
            post("/api/upload",{"name":"Lab.md","text":"Microscope reservations use the laboratory booking form."})
            assert post("/api/ask",{"question":"microscope reservations"})["sources"][0]["name"]=="Lab.md"
            assert len(post("/api/agent",{"question":"Why is ticket 105 blocked?"})["trace"])==2
            assert json.loads(get("/api/evals"))["passed"]==11
            for data,headers,expected in [
                ({"name":"unsafe.txt","text":"password = fictional_test_secret"},{},400),
                ({"name":"unsafe.txt","text":"Plain text"},{"Origin":"https://unrelated.example"},403)]:
                try: post("/api/upload",data,headers)
                except urllib.error.HTTPError as e: assert e.code == expected
                else: raise AssertionError("Guardrail was bypassed")
            print("HTTP smoke test passed: assets, upload, retrieval, tool agent, evals, credential and cross-origin rejection.")
        finally:
            proc.terminate()
            proc.wait()
if __name__=="__main__":main()

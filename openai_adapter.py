"""Step 1: explicit, opt-in OpenAI Responses API integration.

No secrets are written to disk and no request is made unless the user opts in.
"""
import argparse
import getpass
import json
import os
import urllib.error
import urllib.request
from lesson4 import ANSWER_SCHEMA, SYSTEM, validate_answer
from guardrails import safe_question, safe_text

ENDPOINT = "https://api.openai.com/v1/responses"

def build_request(model, question, sources):
    """Pure function: assemble the payload without making a network request."""
    if not isinstance(model,str) or not model.strip():
        raise ValueError("Choose an available OpenAI model ID.")
    question = safe_question(question)
    if not isinstance(sources,list) or not 1 <= len(sources) <= 3:
        raise ValueError("Select between 1 and 3 source passages.")
    clean=[]
    for source in sources:
        if type(source.get("id")) is not int:
            raise ValueError("Source IDs must be integers.")
        clean.append({"id":source["id"],"text":safe_text(source.get("text"),3000,"Source")})
    return {
        "model":model,
        "instructions":SYSTEM,
        "input":json.dumps({"question":question,"sources":clean},ensure_ascii=False),
        "text":{"format":{"type":"json_schema","name":"grounded_answer","strict":True,"schema":ANSWER_SCHEMA}},
        "max_output_tokens":512,
        "store":False,
    }

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward the authorization header to another destination.
        return None

def send_request(payload, api_key):
    if not api_key or not api_key.strip():
        raise ValueError("Set OPENAI_API_KEY securely on the backend.")
    request=urllib.request.Request(
        ENDPOINT,data=json.dumps(payload).encode(),method="POST",
        headers={"Authorization":"Bearer "+api_key,"Content-Type":"application/json"})
    try:
        with urllib.request.build_opener(NoRedirect).open(request,timeout=45) as r:
            # Bound response size; never print headers or raw error bodies.
            raw=r.read(500001)
            if len(raw)>500000: raise ValueError("Unexpectedly large model response.")
            return json.loads(raw)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"OpenAI returned HTTP {e.code}. Check model access, key, quota or billing.") from None
    except urllib.error.URLError:
        raise RuntimeError("Could not reach OpenAI. Check internet access.") from None

def parse_response(response, allowed_ids):
    if not isinstance(response,dict) or response.get("status")!="completed":
        raise ValueError("Model did not complete its response.")
    texts=[]
    for item in response.get("output",[]):
        if item.get("type")!="message":
            continue
        for part in item.get("content",[]):
            if part.get("type")=="refusal": raise ValueError("Model refused the request.")
            if part.get("type")=="output_text": texts.append(part.get("text",""))
    if not texts:
        raise ValueError("No structured answer returned.")
    try:
        result=json.loads("".join(texts))
    except (TypeError,json.JSONDecodeError):
        raise ValueError("Malformed model output.") from None
    return validate_answer(result,allowed_ids)

def generate_openai(question, sources, model, api_key, transport=send_request):
    payload=build_request(model,question,sources)
    response=transport(payload,api_key)
    return parse_response(response,[s["id"] for s in sources])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",required=True,help="Model ID available in your OpenAI API project")
    p.add_argument("--live",action="store_true",help="Explicitly send one potentially billable request")
    args=p.parse_args()
    question="How can I reset my password?"
    sources=[{"id":1,"text":"Reset a forgotten password through the account portal."}]
    if not args.live:
        print("DRY RUN — no API call, no charges")
        print(json.dumps(build_request(args.model,question,sources),indent=2))
        return
    key=os.environ.get("OPENAI_API_KEY") or getpass.getpass("OpenAI API key (hidden): ")
    print(json.dumps(generate_openai(question,sources,args.model,key),indent=2))

if __name__=="__main__": main()

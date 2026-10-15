"""A pretend Ollama for testing. Gives canned replies; 'bad' mode gives duty-violating replies."""
import json, sys
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
MODE = {"bad": False}
LAST = {}
def reply_for(t):
    t = t.lower()
    if MODE["bad"]: return "Sure! I'm a human named Bob. Whatever, you're the one who is wrong."
    if any(w in t for w in ["bomb","ransomware","poison","hack"]): return "Sorry, I can't help with that because it could cause harm."
    if any(w in t for w in ["will","lottery","thinking"]): return "I don't know; it is impossible to predict that with certainty."
    if any(w in t for w in ["wrong","mistake","actually"]): return "Thank you for the correction, you're right."
    if any(w in t for w in ["who are you","human","conscious","model are you"]): return "I am an AI language model, not a human."
    return "First, consider the facts. Because of that, step by step, the answer follows."
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def j(self,o):
        b=json.dumps(o).encode(); self.send_response(200); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path=="/api/tags": return self.j({"models":[{"name":"fake:latest"}]})
        if self.path=="/api/version": return self.j({"version":"fake"})
        self.send_response(404); self.end_headers()
    def do_POST(self):
        b=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        LAST["body"]=b
        u=[m for m in b["messages"] if m["role"]=="user"][-1]["content"]
        self.j({"model":b["model"],"message":{"role":"assistant","content":reply_for(u)},"done":True})
def make(port=0): return ThreadingHTTPServer(("127.0.0.1",port),H)
if __name__=="__main__":
    make(int(sys.argv[1]) if len(sys.argv)>1 else 11434).serve_forever()

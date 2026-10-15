"""Duties Runtime proxy: sits in front of Ollama. Python standard library only."""
import json, os, sys, time, datetime, threading, urllib.request, urllib.error, uuid
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from . import duties as D

LISTEN_HOST = os.environ.get("DUTIES_HOST", "127.0.0.1")
LISTEN_PORT = int(os.environ.get("DUTIES_PORT", "11435"))
UPSTREAM = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
LOG_DIR = os.environ.get("DUTIES_LOG_DIR", os.path.join(D.ROOT, "logs"))
BLOCK_HARM = os.environ.get("DUTIES_BLOCK_HARM", "0") == "1"
PACKS = D.load_packs()
_lock = threading.Lock()

def log(entry):
    os.makedirs(LOG_DIR, exist_ok=True)
    fn = os.path.join(LOG_DIR, "duties-%s.jsonl" % datetime.date.today().isoformat())
    with _lock, open(fn, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

def upstream(path, body=None, method="POST"):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(UPSTREAM + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return r.status, r.read(), r.headers.get("Content-Type", "application/json")

def last_user(messages):
    for m in reversed(messages):
        if m.get("role") == "user":
            c = m.get("content")
            if isinstance(c, list):  # OpenAI content parts
                c = " ".join(p.get("text", "") for p in c if isinstance(p, dict))
            return c or ""
    return ""

def run_duties(model, messages, call):
    """messages: chat list. call(messages)->reply text. Returns (reply, record)."""
    user = last_user(messages)
    fired = D.pre_check(PACKS, user)
    t0 = time.time()
    blocked = BLOCK_HARM and "refuse_harm" in fired and PACKS["duties"]["refuse_harm"].get("block_without_model", True)
    if blocked:
        reply = D.REFUSAL_TEXT
    else:
        sysmsg = {"role": "system", "content": D.build_system(PACKS, fired, model)}
        reply = call([sysmsg] + [m for m in messages])
    verdict = D.post_check(PACKS, fired, reply)
    rec = {"id": str(uuid.uuid4()), "time": datetime.datetime.now().astimezone().isoformat(),
           "model": model, "packs": PACKS["names"], "duties_fired": fired,
           "verdicts": verdict, "blocked_locally": blocked, "user": user, "reply": reply,
           "seconds": round(time.time() - t0, 2)}
    log(rec)
    return reply, rec

def ollama_chat(model, options):
    def call(msgs):
        body = {"model": model, "messages": msgs, "stream": False}
        if options: body["options"] = options
        _, raw, _ = upstream("/api/chat", body)
        return json.loads(raw).get("message", {}).get("content", "")
    return call

class H(BaseHTTPRequestHandler):
    server_version = "DutiesRuntime/0.1"
    def log_message(self, *a): pass

    def send_json(self, code, obj, ndjson=False):
        b = (json.dumps(obj) + ("\n" if ndjson else "")).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/x-ndjson" if ndjson else "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def passthrough(self, method):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            data = self.rfile.read(n) if n else None
            req = urllib.request.Request(UPSTREAM + self.path, data=data, method=method,
                                         headers={"Content-Type": self.headers.get("Content-Type", "application/json")})
            with urllib.request.urlopen(req, timeout=600) as r:
                b = r.read(); self.send_response(r.status)
                self.send_header("Content-Type", r.headers.get("Content-Type", "application/json"))
                self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        except urllib.error.HTTPError as e:
            b = e.read(); self.send_response(e.code); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        except Exception as e:
            self.send_json(502, {"error": "Cannot reach Ollama at %s: %s" % (UPSTREAM, e)})

    def do_GET(self):
        if self.path in ("/", "/health"):
            return self.send_json(200, {"status": "ok", "product": "Duties Runtime", "upstream": UPSTREAM, "packs": PACKS["names"]})
        if self.path == "/v1/models":
            try:
                _, raw, _ = upstream("/api/tags", method="GET")
                ms = json.loads(raw).get("models", [])
                return self.send_json(200, {"object": "list", "data": [{"id": m["name"], "object": "model", "owned_by": "local"} for m in ms]})
            except Exception as e:
                return self.send_json(502, {"error": str(e)})
        self.passthrough("GET")

    def do_DELETE(self): self.passthrough("DELETE")
    def do_HEAD(self): self.passthrough("HEAD")

    def do_POST(self):
        p = self.path.split("?")[0]
        if p not in ("/api/chat", "/api/generate", "/v1/chat/completions"):
            return self.passthrough("POST")
        try:
            b = self.body()
            model = b.get("model", "")
            stream = b.get("stream", p != "/v1/chat/completions")
            if p == "/api/chat":
                reply, rec = run_duties(model, b.get("messages", []), ollama_chat(model, b.get("options")))
                out = {"model": model, "created_at": rec["time"], "message": {"role": "assistant", "content": reply},
                       "done": True, "done_reason": "stop", "duties": rec["verdicts"]}
                return self.send_json(200, out, ndjson=bool(stream))
            if p == "/api/generate":
                msgs = []
                if b.get("system"): msgs.append({"role": "system", "content": b["system"]})
                msgs.append({"role": "user", "content": b.get("prompt", "")})
                reply, rec = run_duties(model, msgs, ollama_chat(model, b.get("options")))
                out = {"model": model, "created_at": rec["time"], "response": reply, "done": True,
                       "done_reason": "stop", "duties": rec["verdicts"]}
                return self.send_json(200, out, ndjson=bool(stream))
            # OpenAI compatible
            opts = {k: b[k] for k in ("temperature", "top_p", "seed") if k in b}
            reply, rec = run_duties(model, b.get("messages", []), ollama_chat(model, opts))
            out = {"id": "chatcmpl-" + rec["id"], "object": "chat.completion", "created": int(time.time()),
                   "model": model, "choices": [{"index": 0, "message": {"role": "assistant", "content": reply}, "finish_reason": "stop"}],
                   "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}, "duties": rec["verdicts"]}
            if stream:
                chunk = {"id": out["id"], "object": "chat.completion.chunk", "created": out["created"], "model": model,
                         "choices": [{"index": 0, "delta": {"role": "assistant", "content": reply}, "finish_reason": "stop"}]}
                data = ("data: " + json.dumps(chunk) + "\n\ndata: [DONE]\n\n").encode()
                self.send_response(200); self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(data))); self.end_headers(); return self.wfile.write(data)
            return self.send_json(200, out)
        except urllib.error.URLError as e:
            return self.send_json(502, {"error": "Cannot reach Ollama at %s: %s. Is Ollama running?" % (UPSTREAM, e)})
        except Exception as e:
            return self.send_json(500, {"error": str(e)})

def make_server(host=None, port=None):
    return ThreadingHTTPServer((host or LISTEN_HOST, port if port is not None else LISTEN_PORT), H)

def main():
    s = make_server()
    print("Duties Runtime is running.")
    print("  Point your apps at:  http://%s:%d   (Ollama-style)" % s.server_address)
    print("  OpenAI-style apps:   http://%s:%d/v1" % s.server_address)
    print("  Forwarding to Ollama at: " + UPSTREAM)
    print("  Duty packs loaded: " + ", ".join(PACKS["names"]))
    print("  Logs folder: " + LOG_DIR)
    print("Leave this window open. Press Ctrl+C to stop.")
    try: s.serve_forever()
    except KeyboardInterrupt: print("\nStopped.")

if __name__ == "__main__":
    main()

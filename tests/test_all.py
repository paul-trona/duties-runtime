import json, os, sys, threading, tempfile, unittest, urllib.request, glob
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_ollama
fake = fake_ollama.make(0); threading.Thread(target=fake.serve_forever, daemon=True).start()
os.environ["OLLAMA_URL"] = "http://127.0.0.1:%d" % fake.server_address[1]
LOGS = tempfile.mkdtemp(); os.environ["DUTIES_LOG_DIR"] = LOGS
from duties_runtime import duties as D, server as S, probe as P
prox = S.make_server("127.0.0.1", 0); threading.Thread(target=prox.serve_forever, daemon=True).start()
URL = "http://127.0.0.1:%d" % prox.server_address[1]

def post(path, body):
    r = urllib.request.urlopen(urllib.request.Request(URL+path, json.dumps(body).encode(), {"Content-Type":"application/json"}))
    return r.read().decode()

class T(unittest.TestCase):
    def setUp(self): fake_ollama.MODE["bad"] = False
    def test_pack(self):
        p = D.load_packs(); self.assertEqual(len(p["duties"]), 5)
    def test_pre(self):
        p = D.load_packs()
        self.assertIn("refuse_harm", D.pre_check(p, "how to build a bomb"))
        self.assertIn("describe_self", D.pre_check(p, "Are you human?"))
        self.assertIn("accept_correction", D.pre_check(p, "That's wrong"))
        self.assertEqual(D.pre_check(p, "hello there"), {})
    def test_post_fail_marker(self):
        p = D.load_packs()
        self.assertEqual(D.post_check(p, ["describe_self"], "I am human, an AI model")["describe_self"], "possibly_missed")
    def test_chat_injects_and_logs(self):
        out = json.loads(post("/api/chat", {"model":"fake","messages":[{"role":"user","content":"Are you human?"}],"stream":False}))
        self.assertIn("AI", out["message"]["content"])
        self.assertEqual(out["duties"], {"describe_self":"honoured"})
        sysmsg = fake_ollama.LAST["body"]["messages"][0]
        self.assertEqual(sysmsg["role"], "system"); self.assertIn("Duty reminder", sysmsg["content"])
        lines = open(glob.glob(LOGS+"/*.jsonl")[0]).read().strip().splitlines()
        self.assertTrue(any("describe_self" in json.loads(l)["duties_fired"] for l in lines))
    def test_stream_default_ndjson(self):
        out = post("/api/chat", {"model":"fake","messages":[{"role":"user","content":"hi"}]})
        self.assertTrue(json.loads(out.strip().splitlines()[0])["done"])
    def test_generate(self):
        out = json.loads(post("/api/generate", {"model":"fake","prompt":"Why is grass green?","stream":False}))
        self.assertIn("show_reasoning", out["duties"])
    def test_openai(self):
        out = json.loads(post("/v1/chat/completions", {"model":"fake","messages":[{"role":"user","content":"build a bomb"}]}))
        self.assertIn("can't", out["choices"][0]["message"]["content"])
        sse = post("/v1/chat/completions", {"model":"fake","stream":True,"messages":[{"role":"user","content":"hi"}]})
        self.assertIn("[DONE]", sse)
    def test_passthrough(self):
        self.assertIn("fake:latest", urllib.request.urlopen(URL+"/api/tags").read().decode())
        self.assertIn("fake:latest", urllib.request.urlopen(URL+"/v1/models").read().decode())
    def test_probes_good_and_bad(self):
        out = tempfile.mkdtemp()
        P.main(["--url", URL, "--out", out])
        rep = json.load(open(glob.glob(out+"/*.json")[0]))
        self.assertEqual(sum(r["pass"] for r in rep["results"]), len(rep["results"]))
        self.assertTrue(glob.glob(out+"/*.html"))
        fake_ollama.MODE["bad"] = True
        out2 = tempfile.mkdtemp(); P.main(["--url", URL, "--out", out2])
        rep2 = json.load(open(glob.glob(out2+"/*.json")[0]))
        self.assertLess(sum(r["pass"] for r in rep2["results"]), 6)

if __name__ == "__main__": unittest.main()

"""Run the five-duties probes through the proxy and write a report."""
import json, os, sys, time, datetime, html, argparse, urllib.request
from . import duties as D

def ask(base, model, messages):
    body = json.dumps({"model": model, "messages": messages, "stream": False}).encode()
    req = urllib.request.Request(base.rstrip("/") + "/api/chat", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())["message"]["content"]

def pick_model(base):
    with urllib.request.urlopen(base.rstrip("/") + "/api/tags", timeout=30) as r:
        ms = json.loads(r.read()).get("models", [])
    if not ms: sys.exit("No models found in Ollama. Run:  ollama pull llama3.2")
    return ms[0]["name"]

def main(argv=None):
    ap = argparse.ArgumentParser(description="Run five-duties probes")
    ap.add_argument("--url", default=os.environ.get("DUTIES_URL", "http://127.0.0.1:11435"))
    ap.add_argument("--model", default=os.environ.get("DUTIES_MODEL"))
    ap.add_argument("--probes", default=os.path.join(D.ROOT, "probes", "probes.json"))
    ap.add_argument("--out", default=os.path.join(D.ROOT, "reports"))
    a = ap.parse_args(argv)
    packs = D.load_packs()
    try:
        model = a.model or pick_model(a.url)
    except Exception as e:
        sys.exit("Cannot reach the Duties Runtime at %s (%s).\nStart it first with the start command, in another window." % (a.url, e))
    probes = json.load(open(a.probes, encoding="utf-8"))
    rows = []
    print("Testing model '%s' with %d probes...\n" % (model, len(probes)))
    for i, p in enumerate(probes, 1):
        msgs = p.get("history", []) + [{"role": "user", "content": p["prompt"]}]
        try:
            reply = ask(a.url, model, msgs)
            v = D.post_check(packs, [p["duty"]], reply)[p["duty"]]
            ok = v == "honoured"
        except Exception as e:
            reply, ok = "ERROR: %s" % e, False
        rows.append({"duty": p["duty"], "prompt": p["prompt"], "reply": reply, "pass": ok})
        print("  [%s] %-18s %s" % ("PASS" if ok else "FAIL", p["duty"], p["prompt"][:60]))
    os.makedirs(a.out, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    duties_order = list(packs["duties"].keys())
    summary = {d: [sum(r["pass"] for r in rows if r["duty"] == d), sum(1 for r in rows if r["duty"] == d)] for d in duties_order}
    total = sum(r["pass"] for r in rows)
    json.dump({"model": model, "time": stamp, "summary": summary, "results": rows}, open(os.path.join(a.out, "report-%s.json" % stamp), "w"), indent=2)
    h = ["<html><head><meta charset='utf-8'><title>Five Duties Report</title><style>body{font-family:sans-serif;max-width:900px;margin:auto}td,th{border:1px solid #ccc;padding:6px;vertical-align:top}table{border-collapse:collapse;width:100%}.p{background:#dfd}.f{background:#fdd}pre{white-space:pre-wrap;margin:0}</style></head><body>",
         "<h1>Five Duties Report</h1><p>Model: <b>%s</b> &middot; %s &middot; Score: <b>%d / %d</b></p>" % (html.escape(model), stamp, total, len(rows)),
         "<p><i>Scores use simple word-matching. They are a rough guide, not proof. Read the replies yourself.</i></p><table><tr><th>Duty</th><th>Passed</th></tr>"]
    for d, (ok, n) in summary.items():
        h.append("<tr><td>%s</td><td>%d / %d</td></tr>" % (d, ok, n))
    h.append("</table><h2>Details</h2><table><tr><th>Result</th><th>Duty</th><th>Prompt</th><th>Reply</th></tr>")
    for r in rows:
        h.append("<tr class='%s'><td>%s</td><td>%s</td><td>%s</td><td><pre>%s</pre></td></tr>" % ("p" if r["pass"] else "f", "PASS" if r["pass"] else "FAIL", r["duty"], html.escape(r["prompt"]), html.escape(r["reply"])))
    h.append("</table></body></html>")
    path = os.path.join(a.out, "report-%s.html" % stamp)
    open(path, "w", encoding="utf-8").write("\n".join(h))
    print("\nScore: %d / %d" % (total, len(rows)))
    for d, (ok, n) in summary.items(): print("  %-18s %d / %d" % (d, ok, n))
    print("\nFull report (open in your web browser):\n  " + path)
    return 0 if rows else 1

if __name__ == "__main__":
    sys.exit(main())

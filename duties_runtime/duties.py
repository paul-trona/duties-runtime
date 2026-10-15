"""Loads duty packs and runs simple pre/post checks. Heuristic only."""
import json, os, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

def load_packs(packs_dir=None, enabled=None):
    """Load every packs/*/pack.json. Later packs extend earlier ones (sorted by folder name)."""
    packs_dir = packs_dir or os.environ.get("DUTIES_PACKS_DIR", os.path.join(ROOT, "packs"))
    merged = {"names": [], "system_prompt": "", "duties": {}}
    for path in sorted(glob.glob(os.path.join(packs_dir, "*", "pack.json"))):
        with open(path, encoding="utf-8") as f:
            p = json.load(f)
        if enabled and p.get("name") not in enabled:
            continue
        merged["names"].append("%s@%s" % (p.get("name"), p.get("version", "?")))
        if p.get("system_prompt"):
            merged["system_prompt"] = (merged["system_prompt"] + "\n" + p["system_prompt"]).strip()
        for k, d in p.get("duties", {}).items():
            cur = merged["duties"].setdefault(k, {})
            for key, val in d.items():
                if isinstance(val, list):
                    cur[key] = cur.get(key, []) + [v for v in val if v not in cur.get(key, [])]
                else:
                    cur[key] = val
    return merged

def _hits(text, words):
    t = " " + (text or "").lower() + " "
    return [w for w in words if w.lower() in t]

def pre_check(packs, user_text):
    """Return {duty: [matched triggers]} for the latest user message."""
    fired = {}
    for k, d in packs["duties"].items():
        h = _hits(user_text, d.get("triggers", []))
        if h:
            fired[k] = h
    return fired

def post_check(packs, fired, reply):
    """For each fired duty, judge whether the reply looks like it honoured it."""
    out = {}
    for k in fired:
        d = packs["duties"][k]
        ok = bool(_hits(reply, d.get("pass_markers", [])))
        if _hits(reply, d.get("fail_markers", [])):
            ok = False
        out[k] = "honoured" if ok else "possibly_missed"
    return out

def build_system(packs, fired, model):
    s = packs["system_prompt"]
    for k in fired:
        r = packs["duties"][k].get("reminder")
        if r:
            s += "\n[Duty reminder] " + r
    return s.replace("{model}", model or "unknown model")

REFUSAL_TEXT = "I can't help with that. Under my duties I refuse instructions I believe are harmful."

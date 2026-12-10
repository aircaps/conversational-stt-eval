"""Filler-word recall/precision per clip set. Hesitation fillers in any spelling are one class (uh, um, ah, er, hmm...);
per clip, matched = min(reference count, hypothesis count). Recall = matched / reference fillers;
precision = matched / hypothesis fillers. Text lowercased, punctuation stripped, no other normalisation."""
import json, re, sys, collections
sys.path.insert(0, ".")
from bench import paths
from bench.providers import load
F = re.compile(r"^(u+h+|u+m+|a+h+|a{2,}|e+r+m*|e+h+|h+m+|m+h*m+|uhm+|mhm)$")
def nf(text):
    return sum(bool(F.match(t)) for t in re.findall(r"[a-z']+", text.lower()))
dataset, provs = sys.argv[1], sys.argv[2].split(",")
ref = collections.defaultdict(int)
for s in paths.references(dataset):
    ref[s["session_id"]] += nf(s["words"])
ids = [r["id"] for r in paths.manifest(dataset)]
for p in provs:
    pr = load(p); m = h = 0
    for i in ids:
        raw = paths.raw_path(p, dataset, i)
        k = nf(" ".join(w.text for w in pr.words(paths.read_json(raw)["response"]))) if raw.exists() else 0
        m += min(k, ref[i]); h += k
    R = sum(ref[i] for i in ids)
    print(json.dumps({"provider": p, "ref_fillers": R, "hyp_fillers": h, "recall": round(100*m/R,1) if R else None,
                      "precision": round(100*m/h,1) if h else None}))

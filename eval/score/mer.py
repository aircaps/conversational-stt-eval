"""Mixed error rate (MER) on a code-switched clip set: Chinese counted per character, English per word.
Both sides: lowercase, punctuation removed, full-width to half-width; no filler removal. Hypothesis = all words in
time order. Pooled over clips; also by the set's per-clip language label (zh / en / mixed)."""
import json, re, sys, unicodedata
sys.path.insert(0, ".")
from bench import paths
from bench.providers import load
try:
    import opencc; _t2s = opencc.OpenCC("t2s").convert
except Exception:
    _t2s = lambda s: s

def ed(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]

CJK = r"㐀-䶿一-鿿豈-﫿"
def toks(s):
    s = _t2s(unicodedata.normalize("NFKC", s)).lower()
    s = re.sub(rf"[^\w{CJK}' ]+", " ", s).replace("_", " ")
    out = []
    for piece in re.findall(rf"[{CJK}]|[a-z0-9']+", s):
        out.append(piece.strip("'")) if piece.strip("'") else None
    return out

dataset, provs = sys.argv[1], sys.argv[2].split(",")
labels = json.load(open(paths.DATA / dataset / "labels.json"))
refs = {s["session_id"]: s["words"] for s in paths.references(dataset)}
ids = [r["id"] for r in paths.manifest(dataset)]
res = {}
for p in provs:
    pr, agg = load(p), {}
    for i in ids:
        raw = paths.raw_path(p, dataset, i)
        ws = pr.words(paths.read_json(raw)["response"]) if raw.exists() else []
        e, n = ed(toks(refs[i]), toks(" ".join(w.text for w in ws))), len(toks(refs[i]))
        for k in ("all", labels[i]):
            a = agg.setdefault(k, [0, 0, 0]); a[0] += e; a[1] += n; a[2] += 1
    res[p] = {k: {"mer": round(100 * v[0] / v[1], 2), "clips": v[2], "ref_tokens": v[1]} for k, v in agg.items()}
print(json.dumps(res, indent=1, ensure_ascii=False))

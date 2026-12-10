"""Mixed error rate (MER) on a code-switched clip set: Chinese counted per character, English per word.
Both sides: lowercase, punctuation removed, full-width to half-width; no filler removal. Hypothesis = all words in
time order. Pooled over clips; also by the set's per-clip language label (zh / en / mixed). Paired bootstrap
(2,000 resamples) of each provider vs the first, as in wer.py."""
import json, random, re, sys, unicodedata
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
res, per = {}, {}
for p in provs:
    pr, agg = load(p), {}
    per[p] = {}
    for i in ids:
        raw = paths.raw_path(p, dataset, i)
        ws = pr.words(paths.read_json(raw)["response"]) if raw.exists() else []
        e, n = ed(toks(refs[i]), toks(" ".join(w.text for w in ws))), len(toks(refs[i]))
        per[p][i] = (e, n)
        for k in ("all", labels[i]):
            a = agg.setdefault(k, [0, 0, 0]); a[0] += e; a[1] += n; a[2] += 1
    res[p] = {k: {"mer": round(100 * v[0] / v[1], 2), "clips": v[2], "ref_tokens": v[1]} for k, v in agg.items()}
base = provs[0]
for p in provs[1:]:
    rng, draws = random.Random(0), []
    for _ in range(2000):
        smp = [rng.choice(ids) for _ in ids]
        n = sum(per[p][i][1] for i in smp)
        draws.append(100 * (sum(per[p][i][0] for i in smp) - sum(per[base][i][0] for i in smp)) / n)
    draws.sort()
    gap = 100 * (sum(v[0] for v in per[p].values()) - sum(v[0] for v in per[base].values())) / sum(v[1] for v in per[p].values())
    res[p]["minus_" + base] = [round(gap, 2), round(draws[50], 2), round(draws[1949], 2)]
print(json.dumps(res, indent=1, ensure_ascii=False))

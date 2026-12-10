"""Plain WER (speaker-agnostic, as the Open ASR Leaderboard scores) on a single-speaker clip set.
Hypothesis = every word the provider returned, in time order; reference = the clip's text; both through
bench.normalize (the leaderboard's normaliser + the benchmark's two formatting rules). Pooled over clips.
Missing/failed clips count as empty transcripts. Paired bootstrap (2,000 resamples) for each provider vs the first."""
import json, random, re, sys
from collections import defaultdict
sys.path.insert(0, ".")
from bench import paths
from bench.normalize import normalize as _bench_norm
from bench.open_asr.normalizer import EnglishTextNormalizer
_hf = EnglishTextNormalizer()
MODE = sys.argv[3] if len(sys.argv) > 3 else "bench"
def normalize(t, lang):
    return _hf(t) if MODE == "hf" else _bench_norm(t, lang)
from bench.providers import load

def ed(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]

dataset, provs = sys.argv[1], sys.argv[2].split(",")
recs = paths.manifest(dataset)
refs = {s["session_id"]: s["words"] for s in paths.references(dataset)}
per = {}
for p in provs:
    pr, rows = load(p), {}
    for r in recs:
        raw = paths.raw_path(p, dataset, r["id"])
        ws = pr.words(paths.read_json(raw)["response"]) if raw.exists() else []
        ws = sorted(ws, key=lambda w: w.start or 0.0) if all(w.start is not None for w in ws) else ws
        ref = normalize(refs.get(r["id"], ""), "en").split()
        hyp = normalize(" ".join(w.text for w in ws), "en").split()
        rows[r["id"]] = (ed(ref, hyp), len(ref), raw.exists())
    per[p] = rows
ids = [r["id"] for r in recs]
groups = defaultdict(list)
for rec in recs:
    if dataset == "edacc":
        match = re.search(r"\bspeaker=(EDACC-C\d+)-", rec["source"])
        if not match:
            raise ValueError(f"Missing EdAcc conversation ID for {rec['id']}")
        unit = match.group(1)
    else:
        unit = rec["id"]
    groups[unit].append(rec["id"])
base = provs[0]
out = {}
for p in provs:
    e = sum(per[p][i][0] for i in ids); n = sum(per[p][i][1] for i in ids)
    missing = sum(not per[p][i][2] for i in ids)
    row = {"wer": round(100 * e / n, 2), "errors": e, "ref_words": n, "clips": len(ids), "missing": missing}
    if p != base:
        rng = random.Random(0); draws = []
        units = [(sum(per[p][i][0] - per[base][i][0] for i in group),
                  sum(per[p][i][1] for i in group)) for group in groups.values()]
        for _ in range(2000):
            sample = [rng.choice(units) for _ in units]
            draws.append(100 * sum(delta for delta, _ in sample) / sum(words for _, words in sample))
        draws.sort()
        row["minus_" + base] = [round(100 * (e - sum(per[base][i][0] for i in ids)) / n, 2), round(draws[50], 2), round(draws[1949], 2)]
    out[p] = row
print(json.dumps(out, indent=1))

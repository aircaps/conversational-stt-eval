"""EdAcc: pooled WER per accent group (the dataset's `accent` field), same normalisation as wer.py.
usage: python eval/score/edacc_accents.py aircaps,speechmatics,parakeet_v3"""
import collections, re, sys
sys.path.insert(0, ".")
from bench import paths
from bench.normalize import normalize
from bench.providers import load

def ed(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]

provs = sys.argv[1].split(",")
recs = paths.manifest("edacc")
refs = {s["session_id"]: normalize(s["words"], "en").split() for s in paths.references("edacc")}
accent = {r["id"]: re.search(r"accent=(.*)$", r["source"]).group(1) for r in recs}
err = {p: {} for p in provs}
for p in provs:
    pr = load(p)
    for r in recs:
        raw = paths.raw_path(p, "edacc", r["id"])
        ws = pr.words(paths.read_json(raw)["response"]) if raw.exists() else []
        ws = sorted(ws, key=lambda w: w.start or 0.0) if all(w.start is not None for w in ws) else ws
        err[p][r["id"]] = ed(refs[r["id"]], normalize(" ".join(w.text for w in ws), "en").split())
groups = collections.defaultdict(list)
for i, a in accent.items():
    groups[a].append(i)
print("| Accent | Clips | Words | " + " | ".join(provs) + " |")
print("|---|---|---|" + "---|" * len(provs))
for a, ids in sorted(groups.items(), key=lambda kv: -sum(len(refs[i]) for i in kv[1])):
    n = sum(len(refs[i]) for i in ids)
    print(f"| {a} | {len(ids)} | {n} | " + " | ".join(f"{100 * sum(err[p][i] for i in ids) / n:.1f}" for p in provs) + " |")

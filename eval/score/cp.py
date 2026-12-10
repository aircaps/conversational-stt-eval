"""cpWER (speaker-attributed) on multi-speaker sets, same normalisation as score_orc.py."""
import os, sys
sys.path.insert(0, ".")
import meeteval
from meeteval.io import SegLST
from bench import paths
from bench.score import _normalized
from bench.hyp import build
ds, provs = sys.argv[1], sys.argv[2].split(",")
excl = set(filter(None, os.environ.get("EXCLUDE", "").split(",")))
recs = {r["id"]: r for r in paths.manifest(ds) if r["id"] not in excl}
lang = os.environ.get("NORM_LANG")
if lang:
    recs = {k: {**v, "language": lang} for k, v in recs.items()}
ref = _normalized([s for s in paths.references(ds) if s["session_id"] in recs], recs)
for p in provs:
    build(p, ds)
    hyp = _normalized([s for s in paths.read_json(paths.hypothesis_path(p, ds)) if s["session_id"] in recs], recs)
    r = meeteval.wer.cpwer(SegLST(ref), SegLST(hyp))
    e = sum(v.errors for v in r.values()); n = sum(v.length for v in r.values())
    print(f"{p} {ds} cpWER {100*e/n:.2f} (ins {sum(v.insertions for v in r.values())} del {sum(v.deletions for v in r.values())} sub {sum(v.substitutions for v in r.values())}, ref {n})")

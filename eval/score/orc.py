"""Speaker-agnostic tcORC-WER (MeetEval, collar 5 s) on whole recordings, after the benchmark's own normalisation
(bench.score). Reference segments are assigned to the provider's speaker streams optimally, so speaker labels never
count. Env: NORM_LANG (normalise every arm as this language), EXCLUDE (comma-separated recording ids),
HYP_WORDLEVEL=1 (each hypothesis word keeps its own times; used for every published Miami number),
METRIC=orc (plain ORC-WER, for DAI English, whose long reference segments make the time constraint invalid)."""
import sys, collections
sys.path.insert(0, ".")
import meeteval
from meeteval.io import SegLST
from bench import paths
from bench.score import _normalized
from bench.hyp import build

dataset, provs = sys.argv[1], sys.argv[2].split(",")
import os
recs = {r["id"]: {**r, "language": os.environ.get("NORM_LANG", r["language"])} for r in paths.manifest(dataset)}
EXCL = set(filter(None, os.environ.get("EXCLUDE", "").split(",")))
recs = {k: v for k, v in recs.items() if k not in EXCL}
ref = _normalized([s for s in paths.references(dataset) if s["session_id"] in recs], recs)
for p in provs:
    build(p, dataset)
    raw = [s for s in paths.read_json(paths.hypothesis_path(p, dataset)) if s["session_id"] in recs]
    if os.environ.get("HYP_WORDLEVEL"):
        # each hypothesis word normalised alone, keeping its own times (no runs, so no interpolated times)
        from bench.normalize import normalize
        hyp = [{**s, "words": w, "end_time": s["end_time"] if s["end_time"] is not None else s["start_time"]}
               for s in raw for w in [normalize(s["words"], recs[s["session_id"]]["language"])] if w and s["start_time"] is not None]
    else:
        hyp = _normalized(raw, recs)
    if os.environ.get("METRIC") == "orc":   # plain ORC-WER (no time constraint): used for DAI English
        r = meeteval.wer.orcwer(SegLST(ref), SegLST(hyp))
    else:
        r = meeteval.wer.tcorcwer(SegLST(ref), SegLST(hyp), collar=5)
    e = sum(v.errors for v in r.values()); n = sum(v.length for v in r.values())
    ins = sum(v.insertions for v in r.values()); dele = sum(v.deletions for v in r.values()); sub = sum(v.substitutions for v in r.values())
    print(f"{p} {dataset} {'ORC-WER' if os.environ.get('METRIC') == 'orc' else 'tcORC-WER'} {100*e/n:.2f}  (ins {ins} del {dele} sub {sub}, ref words {n})")
    print("  per recording:", {k: round(100 * v.errors / v.length, 1) for k, v in sorted(r.items())})

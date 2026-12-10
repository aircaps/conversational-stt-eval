import json, sys, statistics as st
from pathlib import Path
def q(xs, p):
    xs = sorted(xs); i = (len(xs) - 1) * p; lo = int(i); hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)
out = {}
for f in Path(sys.argv[1]).glob("*.jsonl"):
    rows = [json.loads(l) for l in f.open() if l.strip()]
    ok = [r for r in rows if r["ok"] is True]
    d = {"failed": len(rows) - len(ok)}
    groups = {"short": [r for r in ok if r["dataset"] == "monsoon_en_in"],
              "dai": [r for r in ok if r["dataset"] == "dai_en"], "miami": [r for r in ok if r["dataset"] == "miami"]}
    for g, rs in groups.items():
        if not rs: continue
        lat = [r["latency"] for r in rs]; rtf = [r["latency"] / r["seconds"] for r in rs]
        d[g] = {"n": len(rs), "audio_s_mean": round(st.mean(r["seconds"] for r in rs), 1),
                "p50": round(q(lat, .5), 2), "p90": round(q(lat, .9), 2), "max": round(max(lat), 2),
                "rtf_median": round(q(rtf, .5), 4), "rtf_total": round(sum(lat) / sum(r["seconds"] for r in rs), 4)}
    out[f.stem] = d
print(json.dumps(out, indent=1))

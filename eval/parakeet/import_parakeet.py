"""Wrap downloaded Parakeet JSON outputs (out/<dataset>/<id>.json) as bench raw responses."""
import json, sys
from pathlib import Path
sys.path.insert(0, ".")
from bench import paths
src = Path(sys.argv[1]); prov = sys.argv[2] if len(sys.argv) > 2 else "parakeet"
for d in sorted(p for p in src.iterdir() if p.is_dir()):
    n = 0
    for f in d.glob("*.json"):
        out = paths.raw_path(prov, d.name, f.stem)
        out.parent.mkdir(parents=True, exist_ok=True)
        resp = json.loads(f.read_text())
        paths.write_json(out, {"provider": prov, "model": resp["model"], "dataset": d.name, "recording": f.stem,
                               "request": {"attention": resp["attention"]}, "response": resp})
        n += 1
    print(d.name, n)

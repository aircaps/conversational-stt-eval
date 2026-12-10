"""Latency / RTF, one request at a time per provider (both providers run at once, in separate tasks).
Short: 60 Monsoon clips of 4-20 s (every k-th by id). Long: 6 Miami conversations (~30 min) and 12 DAI recordings.
Latency = send to full transcript (upload, queue, poll included). RTF = latency / audio seconds."""
import asyncio, json, sys, time
from pathlib import Path
sys.path.insert(0, ".")
import httpx
from bench import paths
from bench.providers import load
from bench.run import TIMEOUT

def pick(ds, n, lo=0, hi=1e9):
    recs = sorted((r for r in paths.manifest(ds) if lo <= r["duration"] <= hi), key=lambda r: r["id"])
    k = max(1, len(recs) // n)
    return [(ds, r) for r in recs[::k][:n]]

JOBS = pick("monsoon_en_in", 60, 4, 20) + pick("dai_en", 12) + pick("miami", 6)
OUT = Path("results/latency"); OUT.mkdir(exist_ok=True)

async def run(name):
    prov = load(name)
    f = open(OUT / f"{name}.jsonl", "a")
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        # one untimed warm-up
        ds, r = JOBS[0]
        await prov.transcribe(client, paths.DATA / ds / r["audio"], r["language"], ds)
        for ds, r in JOBS:
            t0 = time.monotonic()
            try:
                await prov.transcribe(client, paths.DATA / ds / r["audio"], r["language"], ds)
                ok = True
            except Exception as e:
                ok = repr(e)[:200]
            el = time.monotonic() - t0
            f.write(json.dumps({"dataset": ds, "id": r["id"], "seconds": r["duration"], "latency": round(el, 3), "ok": ok}) + "\n"); f.flush()

async def main():
    await asyncio.gather(run("aircaps"), run("speechmatics"))

asyncio.run(main())

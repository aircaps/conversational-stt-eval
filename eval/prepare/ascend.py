"""Build data/ascend_test (CAiRE/ASCEND test split: 1,315 Mandarin / English / mixed clips) and data/ascend_test_zh
(same audio and references, language zh). labels.json keeps ASCEND's per-clip language label (zh, en, mixed).
Run from the repo root after eval/fetch.sh."""
import collections, io, json, os, shutil, sys, wave
from pathlib import Path
import pyarrow.parquet as pq
sys.path.insert(0, ".")
from bench.datasets.common import to_wav, wav_seconds, write_dataset

t = pq.read_table("sources/ascend/main/test-00000-of-00001.parquet").to_pylist()
out = Path("data/ascend_test"); (out / "audio").mkdir(parents=True, exist_ok=True)
recs, segs, labels = [], [], {}
for r in t:
    rid = f"ascend_{r['id']}"; dst = out / "audio" / f"{rid}.wav"; data = r["audio"]["bytes"]
    with wave.open(io.BytesIO(data)) as w:
        ok = (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
    if ok:
        dst.write_bytes(data)
    else:
        tmp = dst.with_suffix(".src"); tmp.write_bytes(data); to_wav(tmp, dst); tmp.unlink()
    recs.append({"id": rid, "language": "en", "source": f"CAiRE/ASCEND test id={r['id']} {Path(r['path']).name}"})
    segs.append({"session_id": rid, "speaker": "speaker", "start_time": 0.0, "words": r["transcription"],
                 "end_time": round(wav_seconds(dst), 3)})
    labels[rid] = r["language"]
write_dataset(out, recs, segs)
json.dump(labels, open(out / "labels.json", "w"))
print(len(recs), round(sum(s["end_time"] for s in segs) / 3600, 2), "h", collections.Counter(labels.values()))

zh = Path("data/ascend_test_zh"); zh.mkdir(parents=True, exist_ok=True)
if not (zh / "audio").exists():
    os.symlink((out / "audio").resolve(), zh / "audio")
for f in ("labels.json", "references.seglst.json"):
    shutil.copy(out / f, zh / f)
(zh / "manifest.jsonl").write_text((out / "manifest.jsonl").read_text().replace('"language": "en"', '"language": "zh"'))

"""Build data/monsoon_en_in: audio from the downloaded parquets, references from the `text` column (fetched with
monsoon_texts.py through the HF datasets-server rows API: the same column).
usage: python eval/prepare/monsoon.py sources/monsoon sources/monsoon_texts.json"""
import glob, io, json, re, sys, wave
from pathlib import Path
import pyarrow.parquet as pq
sys.path.insert(0, ".")
from bench.datasets.common import to_wav, wav_seconds, write_dataset

src, texts = Path(sys.argv[1]), json.load(open(sys.argv[2]))
out = Path("data/monsoon_en_in"); (out / "audio").mkdir(parents=True, exist_ok=True)
REPO = "VoiceArena/MonsoonASR-Open-ASR-leaderboard-en-IN@bc1da7b"
for f in sorted(glob.glob(str(src / "data" / "*.parquet"))):
    for row in pq.read_table(f, columns=["audio", "id"]).to_pylist():
        dst = out / "audio" / f"{re.sub(r'[^A-Za-z0-9._-]', '_', row['id'])}.wav"
        if dst.exists():
            continue
        data = row["audio"]["bytes"]
        with wave.open(io.BytesIO(data)) as w:
            ok = (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
        if ok:
            dst.write_bytes(data)
        else:
            tmp = dst.with_suffix(".src"); tmp.write_bytes(data); to_wav(tmp, dst); tmp.unlink()
for p in (out / "audio").glob("*.src"):
    p.unlink()
ids = {re.sub(r"[^A-Za-z0-9._-]", "_", k): k for k in texts}
assert len(ids) == len(texts)
recs, segs = [], []
for rid, orig in sorted(ids.items()):
    dst = out / "audio" / f"{rid}.wav"
    assert dst.exists(), rid
    recs.append({"id": rid, "language": "en", "source": f"{REPO} id={orig}"})
    segs.append({"session_id": rid, "speaker": "speaker", "start_time": 0.0, "words": texts[orig],
                 "end_time": round(wav_seconds(dst), 3)})
write_dataset(out, recs, segs)
print(len(recs), "clips", round(sum(s["end_time"] for s in segs) / 3600, 2), "h")

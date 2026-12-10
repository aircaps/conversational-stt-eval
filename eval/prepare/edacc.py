"""Build data/edacc: every clip of the EdAcc test split (edinburghcstr/edacc, revision d9ae7bd), 9,289 clips, 16.9 h.
Audio is resampled from 32 kHz to 16 kHz mono; the reference is the `text` column as published (its tags such as
<LAUGH> are removed by the normaliser). Clip ids are <shard>_<row>, e.g. test-00003_00412; each clip's speaker and
accent are kept in the manifest's `source` field (eval/score/edacc_accents.py reads them).
usage: python eval/prepare/edacc.py sources/edacc"""
import glob, subprocess, sys
from pathlib import Path
import pyarrow.parquet as pq
sys.path.insert(0, ".")
from bench.datasets.common import wav_seconds, write_dataset

src, out = Path(sys.argv[1]), Path("data/edacc")
(out / "audio").mkdir(parents=True, exist_ok=True)
recs, segs = [], []
for f in sorted(glob.glob(str(src / "data" / "test-*.parquet"))):
    shard = Path(f).name.split("-of-")[0]
    for i, r in enumerate(pq.read_table(f, columns=["audio", "speaker", "text", "accent"]).to_pylist()):
        rid = f"{shard}_{i:05d}"
        dst = out / "audio" / f"{rid}.wav"
        if not dst.exists():
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", "-", "-ac", "1", "-ar", "16000",
                            "-c:a", "pcm_s16le", str(dst)], input=r["audio"]["bytes"], check=True)
        recs.append({"id": rid, "language": "en", "source": f"edinburghcstr/edacc {Path(f).name} row={i} "
                     f"speaker={r['speaker']} accent={r['accent']}"})
        segs.append({"session_id": rid, "speaker": "speaker", "start_time": 0.0, "words": r["text"],
                     "end_time": round(wav_seconds(dst), 3)})
write_dataset(out, recs, segs)
print(len(recs), "clips", round(sum(s["end_time"] for s in segs) / 3600, 2), "h")

"""Build miami (the 12 whole recordings of the Bangor Miami mirror) and csfleurs_{fra,spa} (read
test), plus *_en copies (same audio, language en) for the AirCaps English arm."""
import json, re, sys, random, shutil, os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, ".")
from bench.datasets.common import to_wav, wav_seconds, write_dataset

def ts(s):
    h, m, x = s.split(":"); return int(h) * 3600 + int(m) * 60 + float(x)

def clean(t):
    t = t.replace("_", " ")
    t = re.sub(r"(\w)@\S*", r"\1", t)            # Carmencita@:eng -> Carmencita
    t = re.sub(r"(?:^|\s)(?:&=\S+|\+\S*)", " ", t)  # &=laugh, +" +/. markers
    t = re.sub(r"\b(\w+)'(?=[\s.,?!]|$)", r"\1's", t)  # mirror dropped the s of 's
    return re.sub(r"\s+", " ", t).strip()

def copy_en(name, lang):
    src, dst = Path(f"data/{name}"), Path(f"data/{name}_en")
    dst.mkdir(parents=True, exist_ok=True)
    if not (dst / "audio").exists(): os.symlink((src / "audio").resolve(), dst / "audio")
    shutil.copy(src / "references.seglst.json", dst)
    (dst / "manifest.jsonl").write_text((src / "manifest.jsonl").read_text().replace(f'"language": "{lang}"', '"language": "en"'))

# --- Miami
vtt = open("sources/miami/miamiCorpus_merged.vtt").read()
convs = []
for block in re.split(r"\n(?=NOTE )", vtt)[1:]:
    head, body = block.split("\n", 1)
    name = head.split()[1]; off = ts(re.search(r"offset=(\S+)", head).group(1))
    cues = sorted((ts(a), ts(b), x.strip()) for a, b, x in re.findall(r"(\S+) --> (\S+)\n(.*?)(?:\n\n|\Z)", body, re.S))
    convs.append((name, off, cues))
out = Path("data/miami"); (out / "audio").mkdir(parents=True, exist_ok=True)
recs, segs = [], []
for name, off, cues in convs:
    dur = float(re.search(rf"NOTE {name} offset=\S+ duration=([\d.]+)s", vtt).group(1))
    to_wav(Path("sources/miami/miamiCorpus_merged.mp3"), out / "audio" / f"{name}.wav", start=off, end=off + dur)
    recs.append({"id": name, "language": "es", "source": f"Luisr-ecu/miami_corpus {name}, whole recording"})
    for k, (a, b, x) in enumerate(cues):
        t = clean(x)
        if t:  # unintelligible markers stay as words: both providers face them alike
            segs.append({"session_id": name, "speaker": f"u{k}", "start_time": round(a - off, 3), "end_time": round(b - off, 3), "words": t})
write_dataset(out, recs, segs); copy_en("miami", "es")
print("miami", len(recs), "recordings", round(sum(float(re.search(rf"NOTE {r['id']} offset=\S+ duration=([\d.]+)s", vtt).group(1)) for r in recs) / 3600, 2), "h", len(segs), "cues")

# --- CS-FLEURS read test
meta = [json.loads(l) for l in open("sources/csfleurs/read/test/metadata.jsonl")]
for code, lang in (("fra", "fr"), ("spa", "es")):
    out = Path(f"data/csfleurs_{code}"); (out / "audio").mkdir(parents=True, exist_ok=True)
    rows = [m for m in meta if m["language"] == f"{code}-eng"]
    recs, segs = [], []
    for m in rows:
        dst = out / "audio" / f"{m['id']}.wav"
        to_wav(Path("sources/csfleurs/read/test") / m["file_name"], dst)
        recs.append({"id": m["id"], "language": lang, "source": f"byan/cs-fleurs read/test {m['file_name']}"})
        segs.append({"session_id": m["id"], "speaker": "speaker", "start_time": 0.0, "end_time": round(wav_seconds(dst), 3), "words": m["text"]})
    write_dataset(out, recs, segs); copy_en(f"csfleurs_{code}", lang)
    print(code, len(recs), round(sum(s["end_time"] for s in segs) / 3600, 2), "h")

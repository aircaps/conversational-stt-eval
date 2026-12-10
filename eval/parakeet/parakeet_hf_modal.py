"""Parakeet TDT 0.6B v3 on EdAcc, without the Modal volume: each GPU task downloads one
source parquet from Hugging Face, decodes every clip with the same ffmpeg command as eval/prepare/ (16 kHz mono
16-bit), transcribes text-only and returns {clip id: text}. As in parakeet_modal.py: clips up to 40 s with full
attention in batches of 32, longer ones one at a time with local attention [128,128]. Clip ids match eval/prepare/.
Parts whose outputs are already in --out are skipped.
usage: modal run eval/parakeet/parakeet_hf_modal.py --out parakeet_out/out_parakeet-tdt-0.6b-v3
then:  python eval/parakeet/import_parakeet.py parakeet_out/out_parakeet-tdt-0.6b-v3 parakeet_v3"""
import json, os
import modal

MODEL = "nvidia/parakeet-tdt-0.6b-v3"
EDACC = ("edinburghcstr/edacc", "d9ae7bd344f0562b766ec93ee5ce8f2f9568ce66")
app = modal.App("parakeet-hf-eval")
image = (modal.Image.debian_slim(python_version="3.11")
         .apt_install("ffmpeg", "libsndfile1", "build-essential")
         .pip_install("nemo_toolkit[asr]==2.4.0", "soundfile", "pyarrow==17.0.0", "numpy<2", "huggingface_hub"))


@app.function(image=image, gpu="H100", timeout=2 * 3600)
def run(dataset: str, part: str):
    import subprocess
    import numpy as np, pyarrow.parquet as pq
    import nemo.collections.asr as nemo_asr
    from huggingface_hub import hf_hub_download
    path = hf_hub_download(EDACC[0], f"data/{part}", repo_type="dataset", revision=EDACC[1])
    shard = part.split("-of-")[0]
    rows = pq.read_table(path, columns=["audio"]).to_pylist()
    ids = [f"{shard}_{i:05d}" for i in range(len(rows))]
    audio = []
    for r in rows:
        pcm = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", "-", "-ac", "1", "-ar", "16000", "-f", "s16le",
                              "-"], input=r["audio"]["bytes"], capture_output=True, check=True).stdout
        audio.append(np.frombuffer(pcm, np.int16).astype(np.float32) / 32768)
    del rows
    model = nemo_asr.models.ASRModel.from_pretrained(MODEL).eval()
    short = [i for i, a in enumerate(audio) if len(a) <= 40 * 16000]
    long_ = [i for i, a in enumerate(audio) if len(a) > 40 * 16000]
    out = {}

    def go(idx, bs):
        for j in range(0, len(idx), bs):
            part_ = idx[j:j + bs]
            hyps = model.transcribe([audio[i] for i in part_], batch_size=bs, verbose=False)
            out.update({ids[i]: h.text for i, h in zip(part_, hyps)})
    go(short, 32)
    if long_:
        model.change_attention_model("rel_pos_local_attn", [128, 128])
        model.change_subsampling_conv_chunking_factor(1)
        go(long_, 1)
    return dataset, part, out


@app.local_entrypoint()
def main(out: str):
    from huggingface_hub import list_repo_files
    edacc = sorted(f.split("/")[-1] for f in list_repo_files(EDACC[0], repo_type="dataset", revision=EDACC[1])
                   if f.startswith("data/test-"))
    jobs = [("edacc", f) for f in edacc]
    have = {f[:10] for f in os.listdir(f"{out}/edacc")} if os.path.isdir(f"{out}/edacc") else set()
    jobs = [j for j in jobs if j[1][:10] not in have]
    for r in run.starmap(jobs, return_exceptions=True):
        if isinstance(r, Exception):
            print("FAILED", repr(r)[:300], flush=True)
            continue
        dataset, part, texts = r
        os.makedirs(f"{out}/{dataset}", exist_ok=True)
        for k, t in texts.items():
            json.dump({"model": MODEL, "attention": "full", "text": t,
                       "words": [{"word": w, "start": None, "end": None} for w in t.split()]},
                      open(f"{out}/{dataset}/{k}.json", "w"))
        print(dataset, part, len(texts), flush=True)

"""One-off eval: NVIDIA Parakeet TDT 1.1B (nvidia/parakeet-tdt-1.1b) on prepared benchmark audio in a Modal volume.
Files up to 40 s: the model card's default (full attention). Longer files: NVIDIA's long-audio setting
(local attention [128,128], conv chunking), so each file is transcribed whole. Writes one JSON per file."""
import json, os
import modal

app = modal.App("parakeet-tdt-eval")
vol = modal.Volume.from_name("parakeet-eval", create_if_missing=True)
image = (modal.Image.debian_slim(python_version="3.11")
         .apt_install("ffmpeg", "libsndfile1", "build-essential")
         .pip_install("nemo_toolkit[asr]==2.4.0", "soundfile", "pyarrow==17.0.0", "numpy<2")
         .env({"HF_HUB_ENABLE_HF_TRANSFER": "0"}))


@app.function(image=image, gpu="H100", volumes={"/v": vol}, timeout=3 * 3600)
def run(dataset: str, model_name: str = "nvidia/parakeet-tdt-1.1b"):
    import soundfile as sf
    import nemo.collections.asr as nemo_asr
    model = nemo_asr.models.ASRModel.from_pretrained(model_name).eval()
    tag = model_name.split("/")[-1]
    src, out = f"/v/audio/{dataset}", (f"/v/out/{dataset}" if tag == "parakeet-tdt-1.1b" else f"/v/out_{tag}/{dataset}")
    os.makedirs(out, exist_ok=True)
    files = sorted(f for f in os.listdir(src) if f.endswith(".wav") and not os.path.exists(f"{out}/{f[:-4]}.json"))
    dur = {f: sf.info(f"{src}/{f}").duration for f in files}
    short = [f for f in files if dur[f] <= 40]
    long_ = [f for f in files if dur[f] > 40]

    def go(batch, bs, stamps=True):
        for i in range(0, len(batch), bs):
            part = batch[i:i + bs]
            hyps = model.transcribe([f"{src}/{f}" for f in part], batch_size=bs, timestamps=stamps, verbose=False)
            for f, h in zip(part, hyps):
                if stamps:
                    words = [{"word": w["word"], "start": w["start"], "end": w["end"]} for w in (h.timestamp or {}).get("word", [])]
                else:  # short clips: text only (NeMo's word-offset code fails on empty outputs); WER needs no times
                    words = [{"word": w, "start": None, "end": None} for w in h.text.split()]
                json.dump({"model": model_name, "attention": mode, "text": h.text, "words": words},
                          open(f"{out}/{f[:-4]}.json", "w"))
            vol.commit()

    mode = "full"
    go(short, 32, stamps=False)
    if long_:
        model.change_attention_model("rel_pos_local_attn", [128, 128])
        model.change_subsampling_conv_chunking_factor(1)
        mode = "local[128,128]"
        go(long_, 1)
    vol.commit()
    return dataset, len(short), len(long_)


@app.local_entrypoint()
def main(datasets: str, model: str = "nvidia/parakeet-tdt-1.1b"):
    ds = datasets.split(",")
    for r in run.map(ds, [model] * len(ds)):
        print(r)

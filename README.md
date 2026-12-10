# Conversational and code-switched speech: AirCaps A5S Async vs Speechmatics and NVIDIA Parakeet

AirCaps PBC evaluated the three systems on conversational and code-switched speech. The [report](results/report.pdf) includes seven test sets. Saved outputs for six sets can be scored without model inference. The DAI English agreement restricts redistribution of its outputs.

## Results

Error rate in %, lower is better. All systems run on 9 December 2026 on the same audio.

| Test set | What it tests | Metric | AirCaps A5S Async | Speechmatics Enhanced | Parakeet TDT 0.6B v3 |
|---|---|---|---|---|---|
| DAI English (48 recordings, 2 h) | Two people talking over each other | ORC-WER | **5.10** | 13.76 | 14.35 |
| | ...and who said each word | cpWER | **5.10** | 14.01 | no speaker labels |
| Monsoon en-IN (2,102 clips, 5.6 h) | Indian-accented English | WER | **3.68** | 4.69 | 4.31 |
| EdAcc (9,289 clips, 16.9 h) | Conversational English, 24 accent groups | WER | **16.13** | 19.00 | 17.34 |
| ASCEND (1,315 clips, 0.9 h) | Mandarin ↔ English | MER | **10.47** | 16.73 | 86.67 (no Mandarin) |
| Bangor Miami (11 recordings, 5.6 h) | Spanish ↔ English, whole conversations | tcORC-WER | **25.83** | 32.25 | 37.81 |
| CS-FLEURS fra-eng (307 clips, 0.8 h) | French ↔ English, read | WER | **13.88** | 19.02 | 17.92 |
| CS-FLEURS spa-eng (320 clips, 1.0 h) | Spanish ↔ English, read | WER | **6.73** | 8.12 | 10.08 |

Speaker labels: on the single-speaker clip sets (Monsoon, EdAcc, ASCEND, CS-FLEURS) AirCaps was sent
`speaker_labels=false` (provider `aircaps_nolabels`), which returns one speaker wherever speech is heard. On the
conversations (DAI, Miami) labels stay on. With labels on, AirCaps scores 3.68 (Monsoon), 18.50 (EdAcc), 11.05 (ASCEND),
13.93 and 6.73 (CS-FLEURS fr, es). The difference is EdAcc and ASCEND: these clips are cut from conversations, and
with labels on AirCaps also transcribes the other person's backchannels ("yeah", "hmm") as a second speaker, words the
single-speaker references leave out. Speechmatics keeps its diarization setting on every set; Parakeet has none.

Language settings on the code-switched sets:
- **AirCaps** was sent the main language: `zh`, `es` or `fr`. Sent `en` instead, it scores 11.23, 25.92, 14.35 and 8.79: still ahead of Speechmatics on ASCEND, Miami and
  CS-FLEURS fr, but behind on CS-FLEURS es: AirCaps 8.79 sent `en`
  against Speechmatics 8.12 (AirCaps 6.73 sent `es`).
- **Speechmatics** got its bilingual pack where it has one (`cmn_en`; `es` with `domain: bilingual-en`), else `fr`.
- **Parakeet v3** detects the language itself.

**Filler words** (Monsoon, 540 hesitation tokens such as uh / um / ah / hmm in the references):

| | Recall | Precision |
|---|---|---|
| AirCaps | 84.3 | 58.2 |
| Speechmatics | 35.2 | 74.2 |
| Parakeet v3 | 86.5 | 47.7 |

**Paired bootstrap.** The table gives 95% intervals for the Speechmatics minus AirCaps error rate, in percentage points, across 2,000 paired resamples. EdAcc uses 30 conversations, DAI uses recordings, and the other listed sets use clips.

| Set | Interval |
|---|---|
| DAI (cpWER) | 8.0–10.1 |
| Monsoon | 0.8–1.2 |
| EdAcc | 2.49–3.20 |
| ASCEND (AirCaps sent `en`) | 4.7–6.4 |
| CS-FLEURS fr | 3.9–6.5 |
| CS-FLEURS es | 0.7–2.1 |

**EdAcc by accent** (WER %, the 15 largest groups; `eval/score/edacc_accents.py` prints all 24). AirCaps is ahead
of Parakeet v3 by 1.21 points (95% interval 0.96–1.45) and of Speechmatics by 2.87 (2.49–3.20).

| Accent | Words | AirCaps | Speechmatics | Parakeet v3 |
|---|---|---|---|---|
| Nigerian English | 26,678 | **17.2** | 20.3 | 18.6 |
| Mainstream US English | 18,029 | **16.0** | 18.2 | 17.1 |
| Kenyan English | 15,569 | **15.8** | 19.4 | 17.4 |
| Indian English | 12,190 | **10.7** | 13.0 | 11.5 |
| Spanish | 11,642 | **19.1** | 22.3 | 20.5 |
| Lithuanian | 10,049 | **12.4** | 15.1 | 12.8 |
| Vietnamese | 8,808 | **25.2** | 28.9 | 27.3 |
| Irish English | 8,307 | **12.5** | 14.5 | 12.9 |
| Jamaican English | 7,044 | **20.5** | 23.9 | 22.0 |
| Israeli | 5,190 | **11.6** | 14.2 | 12.7 |
| Ghanain English | 4,364 | **12.1** | 13.8 | 13.2 |
| Italian | 4,119 | **11.7** | 15.1 | 13.6 |
| Chinese | 3,323 | **17.7** | 19.4 | 19.6 |
| Southern British English | 2,787 | **17.3** | 21.3 | 19.2 |
| Scottish English | 2,475 | **20.6** | 25.7 | 21.8 |

**Speed:** one request at a time per provider, both run side by side from one machine. Time runs from sending the file
to having the whole transcript. RTF = total processing time ÷ total audio duration. Per-request rows are in
[`results/latency/`](results/latency/).

| Audio | AirCaps p50 | Speechmatics p50 | AirCaps p90 | Speechmatics p90 | AirCaps RTF | Speechmatics RTF |
|---|---|---|---|---|---|---|
| 60 clips of 4–20 s (Monsoon) | 1.3 s | 2.8 s | 4.0 s | 4.3 s | 0.181 | 0.288 |
| 12 conversations, ~3 min (DAI) | 3.6 s | 14.5 s | 52.8 s | 27.6 s | 0.108 | 0.089 |
| 6 conversations, ~31 min (Miami) | 35.9 s | 85.6 s | 51.7 s | 109.9 s | 0.020 | 0.045 |

Notes:
- **Miami:** one recording, `sastre8`, is left out because the mirror's transcript drifts from its audio. With it,
  AirCaps scores 31.35 and Speechmatics 36.66. The mirror has 12 of the corpus' 56 conversations and no speaker labels,
  so cpWER is not possible there.
- **DAI speed:** three AirCaps requests in a row were slow (24 s, 56 s and 139 s), which sets its p90 and RTF.

## Reproduce

Requirements:
- Python 3.12 and [uv](https://docs.astral.sh/uv/), plus `ffmpeg` and the `hf` CLI.
- API keys for the hosted providers.
- For Parakeet, a [Modal](https://modal.com) account (one H100).

```bash
uv sync --extra prep
cp .env.example .env    # For new API runs, fill in the keys and source this file with set -a enabled.
export HF_TOKEN=...     # DAI-ASR is gated: accept its terms on Hugging Face first
```

**1. Download** the sources into `sources/`, about 15 GB:

```bash
eval/fetch.sh --public-only     # omit --public-only to include gated DAI English
```

**2. Build** the test sets under `data/`. Each set gets 16 kHz mono WAV audio, a `manifest.jsonl` and references in SegLST.

```bash
uv run bench prep dai_en --source sources/dai   # only when DAI English was downloaded
uv run python eval/prepare/monsoon_texts.py
uv run python eval/prepare/monsoon.py sources/monsoon sources/monsoon_texts.json
uv run python eval/prepare/ascend.py          # also data/ascend_test_zh (language zh)
uv run python eval/prepare/miami_csfleurs.py  # also *_en copies (language en)
uv run python eval/prepare/edacc.py sources/edacc
```

**3. Run** the hosted providers. Raw responses go to `results/raw/<provider>/<dataset>/`.

The AirCaps arms are the native-language sets plus the `_en` copies. AirCaps processes 5 async jobs per account at
once and queues the rest, so `configs/local.yaml` may raise `concurrency`.

```bash
uv run bench run --providers aircaps --datasets dai_en,miami,miami_en
uv run bench run --providers aircaps_nolabels --datasets monsoon_en_in,edacc,ascend_test,ascend_test_zh,csfleurs_fra,csfleurs_fra_en,csfleurs_spa,csfleurs_spa_en
# optional, the labels-on figures quoted above: the same sets with --providers aircaps
uv run bench run --providers speechmatics --datasets dai_en,monsoon_en_in,edacc,ascend_test,miami,csfleurs_fra,csfleurs_spa
```

**4. Run Parakeet v3** on Modal:

```bash
modal volume create parakeet-eval
for d in dai_en monsoon_en_in ascend_test miami csfleurs_fra csfleurs_spa; do
  modal volume put parakeet-eval data/$d/audio /audio/$d
done
modal run eval/parakeet/parakeet_modal.py --datasets dai_en,monsoon_en_in,ascend_test,miami,csfleurs_fra,csfleurs_spa --model nvidia/parakeet-tdt-0.6b-v3
modal volume get parakeet-eval /out_parakeet-tdt-0.6b-v3 parakeet_out
uv run python eval/parakeet/import_parakeet.py parakeet_out/out_parakeet-tdt-0.6b-v3 parakeet_v3
```

EdAcc was run with `eval/parakeet/parakeet_hf_modal.py`, which reads the audio straight from Hugging Face instead of
the Modal volume (same ffmpeg conversion, same clip ids, same 40 s long-audio rule):

```bash
modal run eval/parakeet/parakeet_hf_modal.py --out parakeet_out/out_parakeet-tdt-0.6b-v3
uv run python eval/parakeet/import_parakeet.py parakeet_out/out_parakeet-tdt-0.6b-v3 parakeet_v3
```

- **Long files:** files over 40 s use NVIDIA's long-audio setting, local attention [128,128], so each file is still
  transcribed whole.
- **Short clips:** these are transcribed text-only. NeMo's word-timestamp code fails on empty outputs, and WER needs no times.

**5. Score.**

```bash
uv run python eval/score/wer.py monsoon_en_in aircaps_nolabels,speechmatics,parakeet_v3
uv run python eval/score/fillers.py monsoon_en_in aircaps_nolabels,speechmatics,parakeet_v3
uv run python eval/score/wer.py edacc aircaps_nolabels,speechmatics,parakeet_v3
uv run python eval/score/edacc_accents.py aircaps_nolabels,speechmatics,parakeet_v3
uv run python eval/score/mer.py ascend_test_zh aircaps_nolabels                       # AirCaps sent zh: the 10.47 headline
uv run python eval/score/mer.py ascend_test aircaps_nolabels,speechmatics,parakeet_v3  # AirCaps sent en (11.23), Speechmatics, Parakeet
uv run python eval/score/wer.py csfleurs_fra aircaps_nolabels,speechmatics,parakeet_v3
uv run python eval/score/wer.py csfleurs_spa aircaps_nolabels,speechmatics,parakeet_v3
# DAI requires locally obtained provider outputs.
METRIC=orc uv run python eval/score/orc.py dai_en aircaps,speechmatics,parakeet_v3
uv run python eval/score/cp.py dai_en aircaps,speechmatics
NORM_LANG=en EXCLUDE=sastre8 HYP_WORDLEVEL=1 uv run python eval/score/orc.py miami aircaps,speechmatics,parakeet_v3
```

**6. Measure speed** with the same keys:

```bash
uv run python eval/latency.py
python eval/latency_summary.py results/latency
```

## Scoring rules

- **Normalisation:** every reference and hypothesis goes through the Hugging Face Open ASR Leaderboard's English text
  normaliser plus the benchmark's two formatting rules (`bench/normalize.py`). The Miami arms are all normalised as
  English (`NORM_LANG=en`), so the `es` and `en` arms are scored alike.
- **Single-speaker clips:** pooled WER over all clips. A missing or failed clip counts as an empty transcript.
- **Mandarin–English (MER):** Chinese is counted per character and English per word, after lowercasing, removing
  punctuation and converting full-width to half-width.
- **Multi-speaker recordings:** scored with MeetEval.
  - **cpWER** also scores who said what.
  - **ORC-WER** ignores speaker labels, so systems without diarization compare fairly.
  - **tcORC-WER**, collar 5 s, is used for the 30-minute Miami conversations, where plain ORC-WER runs out of memory.
- **Fillers:** the scorer groups hesitation spellings such as `uh`, `um`, `ah` and `hmm`. It excludes standalone `a`. For each clip, the matched count is the smaller of the reference and hypothesis filler counts.
  - **Recall:** matched count divided by reference count, pooled over clips.
  - **Precision:** matched count divided by hypothesis count, pooled over clips.

## Raw responses

`results/raw/<provider>/<dataset>/<clip>.json.gz` contains the saved scoring output for each clip in the six redistributable sets. The hosted-provider files include request settings and audio checksums. The Parakeet export includes model output and attention settings. Word times are available for its long recordings. Hosted job and file identifiers are omitted.

To reproduce the six public score rows, prepare their references and run the scoring commands in step 5. The latency table can be regenerated directly with `python eval/latency_summary.py results/latency`.

## What is not here

- **Audio and reference transcripts:** these stay with their publishers. `eval/fetch.sh` downloads them, under their
  own licences:
  - DAI-ASR: David AI data use agreement, evaluation only.
  - Monsoon en-IN: CC BY 4.0.
  - EdAcc: CC BY-SA 4.0.
  - ASCEND: CC BY-SA 4.0.
  - Bangor Miami: TalkBank, GPL-3.
  - CS-FLEURS: CC BY-NC 4.0.
- **DAI English raw responses:** DAI-ASR's agreement allows evaluation, not redistribution, so its outputs stay local.

## Licence

The benchmark code is distributed under the [MIT license](LICENSE). The bundled Open ASR normalizer retains its [upstream license](bench/open_asr/LICENSE).

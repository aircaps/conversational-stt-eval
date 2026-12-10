#!/usr/bin/env bash
# Download the public sources into sources/ (not committed). Run from the repo root. About 15 GB.
# DAI-ASR is gated on Hugging Face: accept David AI's terms on the dataset page and export HF_TOKEN first.
set -euo pipefail
mkdir -p sources && cd sources

# DAI English: the 48 recordings listed in manifests/dai_en.jsonl
if [[ "${1:-}" != "--public-only" ]]; then
  python3 -c "import json;print('\n'.join(json.loads(l)['id'] for l in open('../manifests/dai_en.jsonl')))" > dai_ids.txt
  hf download davidai-labs/DAI-ASR-I18N --repo-type dataset --include "data/en/*" \
    $(sed 's#.*#--include audio/&/*#' dai_ids.txt | tr '\n' ' ') --local-dir dai
fi

# Monsoon en-IN, public split (revision used: bc1da7b)
hf download VoiceArena/MonsoonASR-Open-ASR-leaderboard-en-IN --repo-type dataset \
  --revision bc1da7b42ef6e2853123c97bf6d22067e4802d11 --local-dir monsoon

# ASCEND test split
hf download CAiRE/ASCEND --repo-type dataset --include "main/test-*" --local-dir ascend

# Bangor Miami: the public Hugging Face mirror (12 conversations merged into one file, with a WebVTT transcript)
mkdir -p miami
for f in miamiCorpus_merged.mp3 miamiCorpus_merged.vtt; do
  curl -sL "https://huggingface.co/datasets/Luisr-ecu/miami_corpus/resolve/main/$f" -o "miami/$f"
done

# CS-FLEURS read test, French-English and Spanish-English
hf download byan/cs-fleurs --repo-type dataset --include "read/test/metadata.jsonl" \
  --include "read/test/audio/fra/*" --include "read/test/audio/spa/*" --local-dir csfleurs

# EdAcc (Edinburgh International Accents of English Corpus) test split, revision used: d9ae7bd
hf download edinburghcstr/edacc --repo-type dataset --revision d9ae7bd344f0562b766ec93ee5ce8f2f9568ce66 \
  --include "data/test-*" --local-dir edacc

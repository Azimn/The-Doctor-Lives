#!/usr/bin/env bash
set -euo pipefail
mkdir -p smol
for f in config.json tokenizer_config.json tokenizer.json special_tokens_map.json model.safetensors; do
 curl -fsSL "https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/resolve/12fd25f77366fa6b3b4b768ec3050bf629380bac/$f" -o "smol/$f"
done
sha256sum -c smol.sha256
for pair in The-Doctor-Lives:20411088381c7dfedf09a5b0094cd9529cbd27a3 pretorius-2015:853b84dee286e708c7080e04e2ff82b157ed8685; do
 repo=${pair%:*}
 mkdir "$repo-main"
 curl -fsSL "https://codeload.github.com/Azimn/$repo/tar.gz/${pair#*:}" | tar xz --strip-components=1 -C "$repo-main"
done
cp The-Doctor-Lives-main/research/minimus/{m3/mn_reconstruct.c,runtime/mn_epistemic_policy.h} .
gcc -std=c99 -O2 recall.c -lm -o recall
python everyday.py
python hybrid.py
python score_hybrid.py
python everyday_render.py

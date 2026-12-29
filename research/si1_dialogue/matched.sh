#!/usr/bin/env bash
set -eu
scratch=$(mktemp -d)
for item in model check.py train.jsonl epoch2.safetensors recall; do ln -s "$PWD/$item" "$scratch/$item"; done
sed 's/encode(msg)+t.encode(.*\.ids for msg/encode(msg) for msg/;s/Reasoning effort: none\\n//g' evaluate.py > "$scratch/evaluate.py"
sed 's/Reasoning effort: none\\n//g' dialogue.py > "$scratch/dialogue.py"
(cd "$scratch" && python dialogue.py epoch2 --chat-only)
cp "$scratch/epoch2.dialogue.json" epoch2.matched.json

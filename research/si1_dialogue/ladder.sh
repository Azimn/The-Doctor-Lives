#!/usr/bin/env bash
set -euo pipefail
# Run from this directory with llama-cpp-python==0.3.38 installed.
if [ ! -d pretorius-2015-main ]; then
  mkdir pretorius-2015-main
  curl -fsSL https://codeload.github.com/Azimn/pretorius-2015/tar.gz/853b84dee286e708c7080e04e2ff82b157ed8685 | tar xz --strip-components=1 -C pretorius-2015-main
fi
while read -r size rev; do
  if [ ! -f "$size.gguf" ]; then
    curl -fsSL "https://huggingface.co/bartowski/SmolLM2-$size-Instruct-GGUF/resolve/$rev/SmolLM2-$size-Instruct-Q4_K_M.gguf" -o "$size.gguf.part"
    mv "$size.gguf.part" "$size.gguf"
  fi
done < revisions.txt
sha256sum -c ladder.sha256
python ladder.py 1.7B 360M 135M
python ladder.py --solo 1.7B 360M 135M

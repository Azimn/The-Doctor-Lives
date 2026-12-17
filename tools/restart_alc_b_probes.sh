#!/usr/bin/env bash
set -eu
base=/var/tmp/pretorius-v1-acceptance-v1-20261129-171915
export OLLAMA_HOST=127.0.0.1:11440 OLLAMA_MODELS="$base/renderer/models" LLAMA_ARG_THREADS=4 OLLAMA_NO_CLOUD=1
taskset -c 0-3 "$base/renderer/bin/ollama" serve >"$1.probes.log" 2>&1 &
pid=$!
trap 'kill "$pid" || true' EXIT
sleep 2
"$base/venv/bin/python" -I tools/probe_alc_b_expression.py "$1"

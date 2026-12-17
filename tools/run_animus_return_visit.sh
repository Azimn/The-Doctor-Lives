#!/usr/bin/env bash
set -euo pipefail
base=$1; source=$2; evidence=$3; repository=$4
ip link set lo up
export PATH="$base/bin:/usr/bin:/bin"
export OLLAMA_HOST=127.0.0.1:11434 OLLAMA_MODELS="$base/renderer/models" OLLAMA_NO_CLOUD=1 LLAMA_ARG_THREADS=4
export PRETORIUS_PHANTA_DONOR="$(dirname "$evidence")/donors/Phantasmagorium_v0.5_Cabinet_of_Fancy_Complete.zip"
"$base/renderer/bin/ollama" serve > "$evidence/renderer.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
for i in {1..15}; do if curl --noproxy '*' -fsS http://127.0.0.1:11434/api/version; then break; fi; sleep 1; done
curl --noproxy '*' -fsS http://127.0.0.1:11434/api/tags > "$evidence/renderer-tags.json"
work=$(mktemp -d /var/tmp/animus-visit-XXXXXX)
printf '%s\n' "$work" > "$evidence/workspace.txt"
(cd "$source"; find doctor tower.json tower.json.events tower.json.snapshots -type f -print0 | sort -z | xargs -0 sha256sum) > "$evidence/original.sha256"
cp -a "$source/." "$work/"
py="$base/venv/bin/python"
talk() {
 local turn=$1 message=$2
 printf '%s\n' "$message" > "$evidence/$turn.input.txt"
 "$py" -I "$repository/tools/capture_animus_turn.py" --output "$evidence/$turn.trace.jsonl" subject --state "$work/doctor" --model smollm2:135m --say "$message" > "$evidence/$turn.reply.txt"
}
talk visit1-turn1 'I think a folio can be more useful than a morning at the bench. Do you agree?'
talk visit1-turn2 'I meant when you are trying to understand a puzzling result. Would that change your answer?'
"$py" -I -c 'from doctor_lives.small_tower import run_tower_life; import json,sys; print(json.dumps(run_tower_life(sys.argv[1],sys.argv[2],sys.argv[3],authorize=True,opportunities=3,steps=100,require_phantasmagorium=True)))' "$work/doctor" "$base/source/pinned-tower" "$work/tower.json" > "$evidence/between-visits.json"
talk visit2-turn1 'When I was here before, I said the bench was more useful than a folio. Have you given the matter any thought?'
talk visit2-turn2 'I may have got that backwards. What would you do when the folio and your apparatus seem to disagree?'
(cd "$source"; sha256sum --quiet -c "$evidence/original.sha256")

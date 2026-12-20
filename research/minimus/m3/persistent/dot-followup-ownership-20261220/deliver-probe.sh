#!/usr/bin/env bash
set -euo pipefail
d=$(realpath "$1"); old=$(realpath "$2"); fixed=$(realpath "$3"); out=$(realpath -m "$4"); export TOWER_TEST_ROOT=$(realpath "$5")
export TOWER_TEST_RUNTIME=$(dirname "$(dirname "$old")")
here=$(cd "$(dirname "$0")" && pwd); mkdir "$out"
src="$d/off/same-input-topic/native.sqlite3"
jobs=()
for arm in baseline candidate; do
 for kind in attributed; do
  dir="$out/$arm-$kind"; mkdir "$dir"
  cp "$src" "$dir/native.sqlite3"
  for suffix in '' .events .snapshots; do cp -a "$(dirname "$src")/world.json$suffix" "$dir/world.json$suffix"; done
  cp -a "$src.written-transcript" "$dir/native.sqlite3.written-transcript"
  case "$kind" in
  owned) body='I feel worn out.' ;;
  explicit_negative) body='I am not tired.' ;;
  attributed) body='Rosa said: I feel worn out.' ;;
  conflict) body="I feel worn out. I am not tired." ;;
  esac
  exe="$old"; if [[ "$arm" == candidate ]]; then exe="$fixed"; fi
  python3 "$here/followup.py" "$exe" "$dir/native.sqlite3" minimus-autonomous-life "$d/source.key" "$body" passive-deliver > "$dir/result.json" &
  jobs+=("$!")
 done
done
for pid in "${jobs[@]}"; do wait "$pid"; done
python3 - "$out" <<'PY'
import json,sys,pathlib
d=pathlib.Path(sys.argv[1]); r={p.parent.name:json.loads(p.read_text()) for p in d.glob('*/result.json')}
assert len(r)==2 and len({c['first']['initial'] for c in r.values()})==1
for k,c in r.items():
 s=c['second']
 assert s['original_question_unchanged'] and s['competing_question_unchanged']
 expected=k.endswith('-owned') or k in ('baseline-attributed','baseline-conflict')
 assert s['delivered']==s['non_answer_preview']
 assert ('I am rather tired at present.' in s['non_answer_preview'])==expected,(k,s)
print(json.dumps(r,indent=2,sort_keys=True))
PY

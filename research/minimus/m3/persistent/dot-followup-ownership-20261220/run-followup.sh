#!/usr/bin/env bash
set -euo pipefail
d=$(realpath "$1"); exe=$(realpath "$2"); out=$(realpath -m "$3"); export TOWER_TEST_ROOT=$(realpath "$4"); export TOWER_TEST_RUNTIME=$(dirname "$(dirname "$exe")")
here=$(cd "$(dirname "$0")" && pwd); mkdir "$out"
src="$d/off/same-input-topic/native.sqlite3"
for c in positive negative unknown passive; do
 mkdir "$out/$c"; cp "$src" "$out/$c/native.sqlite3"
 for suffix in '' .events .snapshots; do cp -a "$(dirname "$src")/world.json$suffix" "$out/$c/world.json$suffix"; done
 cp -a "$src.written-transcript" "$out/$c/native.sqlite3.written-transcript"
 flags=()
 case "$c" in
 positive) body="I feel worn out." ;;
 negative) body="I am not tired." ;;
 unknown) body="I feel well." ;;
 passive) body="I feel worn out."; flags=(passive) ;;
 esac
 python3 "$here/followup.py" "$exe" "$out/$c/native.sqlite3" minimus-autonomous-life "$d/source.key" "$body" "${flags[@]}" > "$out/$c/result.json"
done
python3 - "$out" <<'PY'
import json,sys,pathlib
d=pathlib.Path(sys.argv[1])
cases={p.parent.name:json.loads(p.read_text()) for p in d.glob('*/result.json')}
assert set(cases)=={'positive','negative','unknown','passive'}
assert len({c['first']['initial'] for c in cases.values()})==1
for k,c in cases.items():
 assert c['first']['answer_outcome']=='not_established'
 if k=='passive':
  assert c['second']['old_answer_outcome']=='not_established'
  assert c['second']['original_question_unchanged']; continue
 a,b=c['first'],c['second']
 assert a['selected_question']!=b['selected_question']
 assert a['receipt_id']!=b['receipt_id'] and a['competing_event']==b['competing_event']
 assert b['answer_outcome']==('not_established' if k=='unknown' else 'established')
 assert b['earlier_receipt_unchanged'] and b['other_unchanged'] and b['cold_replay_same']
print(json.dumps(cases,indent=2,sort_keys=True))
PY

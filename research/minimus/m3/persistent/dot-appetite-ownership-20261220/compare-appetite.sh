#!/usr/bin/env bash
set -euo pipefail
d=$(realpath "$1"); old=$(realpath "$2"); fixed=$(realpath "$3"); out=$(realpath -m "$4")
export TOWER_TEST_ROOT=$(realpath "$5"); export TOWER_TEST_RUNTIME=$(dirname "$(dirname "$old")")
here=$(cd "$(dirname "$0")" && pwd); mkdir "$out"
src="$d/off/same-input-topic/native.sqlite3"
for arm in baseline candidate; do
 jobs=()
 for kind in owned_severe owned_mild reported_severe reported_mild negative conflict mixed; do
  dir="$out/$arm-$kind"; mkdir "$dir"
  cp "$src" "$dir/native.sqlite3"
  for suffix in '' .events .snapshots; do cp -a "$(dirname "$src")/world.json$suffix" "$dir/world.json$suffix"; done
  cp -a "$src.written-transcript" "$dir/native.sqlite3.written-transcript"
  case "$kind" in
   owned_severe) body='I am painfully hungry.' ;;
   owned_mild) body='I could do with something to eat.' ;;
   reported_severe) body='Rosa said: I am painfully hungry.' ;;
   reported_mild) body='Rosa said: I could do with something to eat.' ;;
   negative) body='I am not hungry.' ;;
   conflict) body='I am painfully hungry. I am not hungry.' ;;
   mixed) body='I feel worn out. Rosa said: I am painfully hungry.' ;;
  esac
  exe="$old"; if [[ "$arm" == candidate ]]; then exe="$fixed"; fi
  python3 "$here/followup.py" "$exe" "$dir/native.sqlite3" minimus-autonomous-life "$d/source.key" "$body" passive-deliver > "$dir/result.json" &
  jobs+=("$!")
 done
 for pid in "${jobs[@]}"; do wait "$pid"; done
done
python3 - "$out" <<'PY'
import json,sys,pathlib
d=pathlib.Path(sys.argv[1])
r={p.parent.name:json.loads(p.read_text()) for p in d.glob('*/result.json')}
assert len(r)==14 and len({c['first']['initial'] for c in r.values()})==1
neutral='Good day. I am glad to have another opportunity to talk.'
severe='Good day. I am quite hungry at present.'
mild='Good day. I could do with something to eat.'
expected={
'owned_severe':(severe,severe),'owned_mild':(mild,mild),
'reported_severe':(severe,neutral),'reported_mild':(mild,neutral),
'negative':(neutral,neutral),'conflict':(severe,neutral),
'mixed':('Good day. I am rather tired at present, and could do with something to eat.','Good day. I am rather tired at present.')}
for key,(before,after) in expected.items():
 for arm,text in (('baseline',before),('candidate',after)):
  s=r[f'{arm}-{key}']['second']
  assert s['original_question_unchanged'] and s['competing_question_unchanged']
  assert s['non_answer_preview']==s['delivered']==text,(arm,key,s)
print(json.dumps(r,indent=2,sort_keys=True))
PY

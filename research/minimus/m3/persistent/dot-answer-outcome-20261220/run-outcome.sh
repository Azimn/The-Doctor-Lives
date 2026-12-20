#!/usr/bin/env bash
set -euo pipefail
d=$(realpath "$1"); runtime=$(realpath "$2"); out=$(realpath -m "$3")
here=$(cd "$(dirname "$0")" && pwd)
mkdir "$out"
for arm in before after; do
  for choice in unknown negative positive; do
    folder="$out/$arm-$choice"; mkdir "$folder"
    cp "$d/off/same-input-topic/native.sqlite3" "$folder/native.sqlite3"
    case "$choice" in
      unknown) body="I feel well.";;
      negative) body="I am not tired.";;
      positive) body="I feel worn out.";;
    esac
    if [[ $arm == after ]]; then
      flags=(DISPOSITION=1)
    else
      flags=(DISPOSITION=0 NEW_REPLAY_EXE="$runtime/build-after/minimus-lifecycle")
    fi
    env "${flags[@]}" python3 "$here/check-outcome.py" "$runtime/build-$arm/minimus-lifecycle" "$folder/native.sqlite3" minimus-autonomous-life "$d/source.key" 'Are you tired?' "$body" 'Henry Frankenstein' wrapper-on > "$folder/result.json"
  done
done
python3 - "$out" <<'PY'
from pathlib import Path
import json,sys
path=Path(sys.argv[1])
r={f.parent.name:json.loads(f.read_text()) for f in path.glob('*/result.json')}
assert len(r)==6 and len({i['initial'] for i in r.values()})==1
for case in ('unknown','negative','positive'):
 a,b=r['before-'+case],r['after-'+case]
 assert a['actual_written']==b['actual_written']
 assert b['answer_outcome']==('not_established' if case=='unknown' else 'established')
 assert all(i['other_unchanged'] and i['cold_replay_same'] and i['exact_question_closed'] for i in (a,b))
print(json.dumps(r,indent=2,sort_keys=True))
PY

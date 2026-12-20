#!/usr/bin/env bash
# Usage: bash /path/to/reproduce.sh /empty/scratch-dir
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
D=$(realpath -m "$1")
mkdir -p "$D"; cd "$D"
git clone --branch research/project-minimus https://github.com/Azimn/The-Doctor-Lives.git P
git -C P checkout --detach a6a8d45d022be7a53f838b3b3c4344dd91c212be
git -C P worktree add --detach "$D/ref" 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0
git init -q tower
git -C tower fetch --depth=1 https://github.com/Azimn/Septimus---Web-Sim.git 2e2ffb0658dea77da4b6cece1b783ad236bf30ff
git -C tower checkout --detach FETCH_HEAD
git -C P apply "$here/outer-quote.patch"
mkdir include
curl -fLsS https://sqlite.org/2026/sqlite-amalgamation-3550000.zip > sqlite.zip
unzip -jo sqlite.zip '*/sqlite3.h' '*/sqlite3ext.h' -d include
cd "$D/P/research/minimus/runtime"
build() {
  make -j4 CC=gcc PCRE2_MODE=system BUILD_DIR="build-$1" CPPFLAGS="-I$D/include -DMINIMUS_EXPERIMENT_P4_EXPRESSION -DMINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION" all "${@:2}"
}
build before
git -C "$D/P" apply "$here/answer-outcome.patch"
build after mnemosyne-controls
CPATH="$D/include" python3 test_reply_custody.py certified_situated.h --helper certified_reply.h
export MINIMUS_MATCHED_CYCLE3=1 MINIMUS_MATCHED_VISITOR=1 MINIMUS_TEST_EARLY_DELIVERY=1 MINIMUS_TEST_VISITOR_LEXICAL=1 MINIMUS_TEST_VISITOR_LEXICAL_EXPECT=1 MINIMUS_TEST_SECOND_VISIT=1 MINIMUS_TEST_REJOINDER_NEXT=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
trial() {
  MINIMUS_EXPERIMENT_TOWER_DIRECT_QUOTE_QUESTION="$3" python3 test_autonomous_tower_life.py --root "$D/ref" --tower "$D/tower" --exe "$PWD/build-$1/minimus-lifecycle" --out "$D/$2" --expression-assembly --cycles 24 > "$D/$2.json"
}
trial before paired 0
trial after paired-after 1
bash "$here/run-outcome.sh" "$D/paired" "$PWD" "$D/outcome" > "$D/outcome.json"
python3 "$here/verify_natural.py" "$D/paired-after.json" "$D/paired-after" > "$D/natural-evidence.json"
python3 "$here/verify_natural.py" "$D/paired.json" "$D/paired" > "$D/baseline-natural.json"
python3 "$here/compare-campaign.py" "$D/paired.json" "$D/baseline-natural.json" "$D/paired-after.json" "$D/natural-evidence.json" > "$D/campaign-summary.json"

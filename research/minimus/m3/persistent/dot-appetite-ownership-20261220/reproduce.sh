#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
D=$(realpath -m "$1"); mkdir -p "$D"; cd "$D"
git clone --branch research/dot-minimus-followup-ownership-20261220 https://github.com/Azimn/The-Doctor-Lives.git P
git -C P checkout --detach 38e210d4de07d180b143509467d210eeaebf22bb
git -C P worktree add --detach "$D/ref" 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0
git init -q tower
git -C tower fetch --depth=1 https://github.com/Azimn/Septimus---Web-Sim.git 2e2ffb0658dea77da4b6cece1b783ad236bf30ff
git -C tower checkout --detach FETCH_HEAD
mkdir include
curl -fLsS https://sqlite.org/2026/sqlite-amalgamation-3550000.zip > sqlite.zip
unzip -jo sqlite.zip '*/sqlite3.h' '*/sqlite3ext.h' -d include
cd P/research/minimus/runtime
build() {
 make -j4 CC=gcc PCRE2_MODE=system BUILD_DIR="build-$1" CPPFLAGS="-I$D/include -DMINIMUS_EXPERIMENT_P4_EXPRESSION -DMINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION" all "${@:2}"
}
build before
git -C "$D/P" apply "$here/appetite.patch"
build after mnemosyne-controls
export MINIMUS_MATCHED_CYCLE3=1 MINIMUS_MATCHED_VISITOR=1 MINIMUS_TEST_EARLY_DELIVERY=1 MINIMUS_TEST_VISITOR_LEXICAL=1 MINIMUS_TEST_VISITOR_LEXICAL_EXPECT=1 MINIMUS_TEST_SECOND_VISIT=1 MINIMUS_TEST_REJOINDER_NEXT=1 MINIMUS_EXPERIMENT_TOWER_DIRECT_QUOTE_QUESTION=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
trial() {
 python3 test_autonomous_tower_life.py --root "$D/ref" --tower "$D/tower" --exe "$PWD/build-$1/minimus-lifecycle" --out "$D/$2" --expression-assembly --cycles 24 > "$D/$2.json"
}
trial before paired
trial after paired-after
bash "$here/compare-appetite.sh" "$D/paired" "$PWD/build-before/minimus-lifecycle" "$PWD/build-after/minimus-lifecycle" "$D/cases" "$D/tower" > "$D/appetite-evidence.json"
p=../m3/persistent/dot-answer-outcome-20261220
python3 "$p/verify_natural.py" "$D/paired.json" "$D/paired" > "$D/natural-before.json"
python3 "$p/verify_natural.py" "$D/paired-after.json" "$D/paired-after" > "$D/natural-after.json"
python3 "$p/compare-campaign.py" "$D/paired.json" "$D/natural-before.json" "$D/paired-after.json" "$D/natural-after.json" > "$D/campaign-summary.json"
CPATH="$D/include" python3 test_reply_custody.py certified_situated.h --helper certified_reply.h > "$D/custody.log"
python3 test_reply_candidate.py certified_situated.h > "$D/eligibility.log"
CPATH="$D/include" python3 test_expression_preview.py certified_situated.h > "$D/preview.log"

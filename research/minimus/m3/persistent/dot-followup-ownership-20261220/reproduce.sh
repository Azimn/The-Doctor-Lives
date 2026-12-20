#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
D=$(realpath -m "$1"); mkdir -p "$D"; cd "$D"
git clone --branch research/dot-minimus-answer-outcome-20261220 https://github.com/Azimn/The-Doctor-Lives.git P
git -C P checkout --detach 58b737d49583a2210d691bbd2d712b88c8a762d0
git -C P worktree add --detach "$D/ref" 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0
git init -q tower
git -C tower fetch --depth=1 https://github.com/Azimn/Septimus---Web-Sim.git 2e2ffb0658dea77da4b6cece1b783ad236bf30ff
git -C tower checkout --detach FETCH_HEAD
mkdir include
curl -fLsS https://sqlite.org/2026/sqlite-amalgamation-3550000.zip > sqlite.zip
unzip -jo sqlite.zip '*/sqlite3.h' '*/sqlite3ext.h' -d include
cd "$D/P/research/minimus/runtime"
make -j4 CC=gcc PCRE2_MODE=system BUILD_DIR=build-follow CPPFLAGS="-I$D/include -DMINIMUS_EXPERIMENT_P4_EXPRESSION -DMINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION" all mnemosyne-controls > "$D/native.log"
CPATH="$D/include" python3 test_reply_custody.py certified_situated.h --helper certified_reply.h > "$D/custody.log"
env MINIMUS_MATCHED_CYCLE3=1 MINIMUS_MATCHED_VISITOR=1 MINIMUS_TEST_EARLY_DELIVERY=1 MINIMUS_TEST_VISITOR_LEXICAL=1 MINIMUS_TEST_VISITOR_LEXICAL_EXPECT=1 MINIMUS_TEST_SECOND_VISIT=1 MINIMUS_TEST_REJOINDER_NEXT=1 MINIMUS_EXPERIMENT_TOWER_DIRECT_QUOTE_QUESTION=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 python3 test_autonomous_tower_life.py --root "$D/ref" --tower "$D/tower" --exe "$PWD/build-follow/minimus-lifecycle" --out "$D/paired" --expression-assembly --cycles 24 > "$D/paired.json"
python3 ../m3/persistent/dot-answer-outcome-20261220/verify_natural.py "$D/paired.json" "$D/paired" > "$D/natural-evidence.json"
bash "$here/run-followup.sh" "$D/paired" "$PWD/build-follow/minimus-lifecycle" "$D/followup" "$D/tower" > "$D/follow-evidence.json"
git -C "$D/P" apply "$here/greeting-boundary.patch"
make -j4 CC=gcc PCRE2_MODE=system BUILD_DIR=build-boundary CPPFLAGS="-I$D/include -DMINIMUS_EXPERIMENT_P4_EXPRESSION -DMINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION" all mnemosyne-controls > "$D/boundary-native.log"
bash "$here/compare-probe.sh" "$D/paired" "$PWD/build-follow/minimus-lifecycle" "$PWD/build-boundary/minimus-lifecycle" "$D/probe" "$D/tower" > "$D/probe-evidence.json"
bash "$here/run-followup.sh" "$D/paired" "$PWD/build-boundary/minimus-lifecycle" "$D/follow-fixed" "$D/tower" > "$D/follow-fixed-evidence.json"
env MINIMUS_MATCHED_CYCLE3=1 MINIMUS_MATCHED_VISITOR=1 MINIMUS_TEST_EARLY_DELIVERY=1 MINIMUS_TEST_VISITOR_LEXICAL=1 MINIMUS_TEST_VISITOR_LEXICAL_EXPECT=1 MINIMUS_TEST_SECOND_VISIT=1 MINIMUS_TEST_REJOINDER_NEXT=1 MINIMUS_EXPERIMENT_TOWER_DIRECT_QUOTE_QUESTION=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 python3 test_autonomous_tower_life.py --root "$D/ref" --tower "$D/tower" --exe "$PWD/build-boundary/minimus-lifecycle" --out "$D/paired-fixed" --expression-assembly --cycles 24 > "$D/paired-fixed.json"
python3 ../m3/persistent/dot-answer-outcome-20261220/verify_natural.py "$D/paired-fixed.json" "$D/paired-fixed" > "$D/natural-after.json"
python3 ../m3/persistent/dot-answer-outcome-20261220/compare-campaign.py "$D/paired.json" "$D/natural-evidence.json" "$D/paired-fixed.json" "$D/natural-after.json" > "$D/campaign-summary.json"
bash "$here/deliver-probe.sh" "$D/paired" "$PWD/build-follow/minimus-lifecycle" "$PWD/build-boundary/minimus-lifecycle" "$D/delivery" "$D/tower" > "$D/delivery-evidence.json"
CPATH="$D/include" python3 test_expression_preview.py certified_situated.h > "$D/preview.log"
python3 test_reply_candidate.py certified_situated.h > "$D/candidate.log"
CPATH="$D/include" python3 test_reply_custody.py certified_situated.h --helper certified_reply.h > "$D/fixed-custody.log"

# MINIMUS: no repeated greeting after acknowledged testimony

This isolated experiment follows fe9d2796ea9047595a972fff5b24ee27f06c4d0a. It asks whether a native conversation action can complete without emitting or remembering speech when the available attributed statement was already answered.

The existing eligible-reply query now distinguishes no match, a fresh exact match, and exact testimony already answered with an acknowledged owned delivery. Under the separately opted-in quiet policy, only the last result can withhold the fallback greeting. The native transaction stores an explicit reason on the exact policy ID. The existing authenticated preview exposes that reason, with no content or emission receipt. The host dispatches the underlying Tower action but does not open the speech sink or send an acknowledgment. Missing emissions without a matching native reason still fail. A first greeting, experience report or condition report takes the same path as before. No wider question-recognition behavior is claimed.

## Reproduce

Use native base a6a8d45d022be7a53f838b3b3c4344dd91c212be, Tower source 2e2ffb0658dea77da4b6cece1b783ad236bf30ff, and founder checkout 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0. Apply quiet.patch at the native repository root. Set SQLITE_HEADERS to the SQLite 3.55.0 header directory. From research/minimus/runtime:

```sh
make -s CC=gcc PCRE2_MODE=system BUILD_DIR=build-next \
  CPPFLAGS="-I$SQLITE_HEADERS -DMINIMUS_EXPERIMENT_P4_EXPRESSION -DMINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION" \
  SQLITE_LIBS=-l:libsqlite3.so.0 all mnemosyne-controls
MINIMUS_MATCHED_CYCLE3=1 MINIMUS_MATCHED_VISITOR=1 MINIMUS_TEST_EARLY_DELIVERY=1 \
MINIMUS_TEST_VISITOR_LEXICAL=1 MINIMUS_TEST_VISITOR_LEXICAL_EXPECT=1 MINIMUS_TEST_SECOND_VISIT=1 \
MINIMUS_TEST_REJOINDER_NEXT=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 \
python test_autonomous_tower_life.py --root "$FOUNDER" --tower "$TOWER" \
  --exe "$PWD/build-next/minimus-lifecycle" --out "$EVIDENCE/paired" \
  --expression-assembly --cycles 24 >"$EVIDENCE/paired.json"
python "$EVIDENCE/verify_quiet.py" "$EVIDENCE/paired.json" "$EVIDENCE/paired"
```

The harness forks the same verified native cartridge, Tower snapshot, provider history and written sink after the first acknowledged topical answer. Each arm runs four new processes: original behavior, existing duplicate reply guard, and that guard plus quiet. A withheld turn must complete without a speech file, emission row or own spoken memory. The CLI preview must still explain the decision after the process closes. These are synthetic game events through the real native runtime, not a listener study or proof of natural dialogue. The active campaign is untouched.

The test does not qualify a case where a distinct new question arrives alongside this exact repeated statement. The operator must not enable the mode generally on this evidence. Narrow lexical selection can miss a new turn, and silence differs from autonomously selecting a different action. Next test: use the Tower's genuine held-out testimony variants and a new owned question after a repeated statement, with a safety control that makes silence ineligible if any such question remains unresolved.

## Executed results, Dec 19, 2026 Central

The speaking lineage completed all four native conversations in all three arms. The first arm repeated the topical rejoinder four times. The prior guard replaced it with the same generic greeting four times. The quiet arm emitted zero lines and added zero self-heard memories, while still recording four actual completed Tower actions. Its four selected visitor records had different event IDs but the same attributed text. The other lineage chose four non-speaking actions in every arm, so it adds no positive silence opportunities. Both first contextual deliveries remained acknowledged; the seven matched baseline policies passed their sham/restored equivalence checks.

GCC reported 68 native Mnemosyne integration checks, 36 P5/P6 integration checks and 32 candidate-on P5/P6 integration checks, plus a rerun of the 68 integration checks. The extracted preview lookup passed 7/7 unflagged checks and 12/12 with the experimental option compiled, including missing receipt, wrong policy, wrong epoch, and real ACK precedence. There is no Clang, live voice, or general dialogue result from this run.

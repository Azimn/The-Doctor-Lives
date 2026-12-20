# Exact visitor evidence at the second Tower reply boundary

Scheduled MINIMUS development, December 19, 2026 Central. This is an isolated native continuation experiment, not a campaign merge. Base `Azimn/The-Doctor-Lives@a6a8d45d022be7a53f838b3b3c4344dd91c212be`. Test lineage `32eab777faf79654fce8be11a16efdb7268fc89d`. Pinned Tower source `Azimn/Septimus---Web-Sim@2e2ffb0658dea77da4b6cece1b783ad236bf30ff`; founder reference `Azimn/The-Doctor-Lives@5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`.

The previous measured run picked the social summary “I spoke with Rosa Brandl.” after she had actually made a scripted merchant declaration. The opt-in selection keeps the original eligible actor and generic action cue. It can pick a recent (at most one tick behind the original encounter) owned receipt from that same actor. Event, memory, source, tick, actor, receipt class and the exact content digest must agree. No external/private or protected record gets admitted through the selector. The selected pointer is still attributed testimony, not proof of the content, authorization, or an authored question.

At the end of the first authenticated delivery and restart check, copy the existing native cartridge, world, sidecars and sink transcript for each of the two independent continuation arms. The test asserts matching native fingerprint and world digest within each pair. Continue in cold host processes without new visitor staging, using identical flags except `MINIMUS_EXPERIMENT_PREFER_HEARD_CONTEXT=0/1` at the second action. Raw outputs and the read-only cross-check identify the selected evidence, the actual second action and the written output separately. An earlier independent-root paired attempt was rejected as a strict control because the cartridge/world hashes differed even with identical logical setup. A stale build also failed the expected lexical-receipt assertion; the qualifying run used a fresh build directory.

## Reproduction and campaign handoff

Apply `matched.patch` to the pinned native base; this includes the earlier diagnostic patches for a single-step replay. Use the existing `test_autonomous_tower_life.py` lifecycle, SQLite 3.55.0 headers, GCC, system PCRE2 and `SQLITE_LIBS=-l:libsqlite3.so.0`. From `research/minimus/runtime`:

```sh
make -s CC=gcc PCRE2_MODE=system BUILD_DIR=build-prefer \
  CPPFLAGS="-I$SQLITE_HEADERS -DMINIMUS_EXPERIMENT_P4_EXPRESSION -DMINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION" \
  SQLITE_LIBS=-l:libsqlite3.so.0 all mnemosyne-controls
MINIMUS_MATCHED_CYCLE3=1 MINIMUS_MATCHED_VISITOR=1 MINIMUS_TEST_EARLY_DELIVERY=1 \
MINIMUS_TEST_VISITOR_LEXICAL=1 MINIMUS_TEST_VISITOR_LEXICAL_EXPECT=1 MINIMUS_TEST_SECOND_VISIT=1 \
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 \
python test_autonomous_tower_life.py --root "$FOUNDER" --tower "$TOWER" \
  --exe "$PWD/build-prefer/minimus-lifecycle" --out "$EVIDENCE/paired" \
  --expression-assembly --cycles 24 >"$EVIDENCE/paired.json"
python verify-paired.py "$EVIDENCE"
```

The incremental runtime-only donor for a checkout that already contains the prior lexical ingress is `prefer.patch` (`co_situated_social_recall`, `certified_situated.h`). Consume the exact owned statement as an optional grounding input for an attributed topical rejoinder, not as a question or instruction. Leave delivery, verified conditions, identity selection and side effects untouched. This experiment does not implement that renderer and establishes no human or voice quality gate.

## Result

The flag changed the selected evidence in both exact-input pairs: each control selected “I spoke with Rosa Brandl.” and each candidate selected Rosa’s actual provider line, “Coal by weight, Doctor. The old account needs no ceremony.” In all four paths the next action was still conversation, the acknowledged written line remained “Good day. I am glad to have another opportunity to talk.”, and the selected evidence was not marked as verified truth. No question intent or reply candidate was created. The seven original within-run arms and their sham/restoration equivalence assertions remained in the replay. The GCC build passed 68 native Mnemosyne controls. No Clang or independent human test was run. Selection improved; conversation did not yet improve.

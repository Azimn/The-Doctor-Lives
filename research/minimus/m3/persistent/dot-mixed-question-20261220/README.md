# MINIMUS: give a fresh question priority over repeat-only silence

Research continuation from 10bd6c39fabb8de66221e71502e2a1b862355df8, Dec 20, 2026 Central. No changes to the active campaign or default silence policy.

When the exact coal statement was already answered, older behavior could stop before checking if the same visitor also asked something new. The opt-in candidate now asks the existing native reply-candidate machinery first. For that narrow repeat-only branch, it can consider a recent, unresolved question by the selected visitor in the same Tower epoch, even if the selected social memory is the repeat statement. The new question must be owned, directly heard, newer than the last public line, within four ticks, and independently marked `consider_reply`. Another speaker's question, quoted material, or a deliberate `defer` cannot force a reply. The query only selects a candidate when exactly one qualifies. An authenticated acknowledgment of the exact written reply is still required to close that question. An otherwise unnecessary greeting is discarded within the preparation transaction, before a sink can see it.

The patch also explicitly wraps the candidate subquery in SQLite `json(...)`. Without that, the local SQLite build stored the candidate as a string instead of an object in the extracted eligibility test, and the native realizer expects an object.

## Evidence and limits

- Exact preparation query: 12 existing and 6 new scoped SQLite controls passed. A synthetic, owned same-speaker question displaced the repeated statement; old, deferred, wrong-epoch and wrong-speaker records did not.
- Existing compiled native helpers: 58 reply/ACK custody cases passed, including correct speaker resolution, ACK replay, conditions and uncertainty. This is synthetic custody coverage, not a full-host positive.
- Signed controlled continuations from an acknowledged Tower state did acquire a new Rosa question and a separate Henry question. Rosa's prior event policy chose `defer` in the exercised conditions. In the final matched paired fixture, the comparison emitted the stock greeting; the candidate did not emit, and left both questions unresolved. This is evidence that the candidate does not override a deliberate deferral, not evidence that it answered an eligible question end to end.
- Next: find or design a predeclared controlled scenario that genuinely selects `consider_reply` for the visitor before a repeated testimony, then run exact ACK and source-closure checks in the full native host. Do not count the SQL positive as successful live dialogue.

## Reproduce

Apply mixed-question.patch at native base a6a8d45d022be7a53f838b3b3c4344dd91c212be. The patch includes the previous experimental diagnostic switches. Use pinned Tower 2e2ffb0658dea77da4b6cece1b783ad236bf30ff and founder 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0. Set SQLITE_HEADERS to SQLite 3.55.0 headers. From research/minimus/runtime:

```sh
make -s CC=gcc PCRE2_MODE=system BUILD_DIR=build-final \
  CPPFLAGS="-I$SQLITE_HEADERS -DMINIMUS_EXPERIMENT_P4_EXPRESSION -DMINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION" \
  SQLITE_LIBS=-l:libsqlite3.so.0 all mnemosyne-controls
python test_reply_candidate.py certified_situated.h
python test_expression_question_history.py
C_INCLUDE_PATH="$SQLITE_HEADERS" python test_reply_custody.py certified_situated.h --helper certified_reply.h
MINIMUS_MATCHED_CYCLE3=1 MINIMUS_MATCHED_VISITOR=1 MINIMUS_TEST_EARLY_DELIVERY=1 \
MINIMUS_TEST_VISITOR_LEXICAL=1 MINIMUS_TEST_VISITOR_LEXICAL_EXPECT=1 MINIMUS_TEST_SECOND_VISIT=1 \
MINIMUS_TEST_REJOINDER_NEXT=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 \
python test_autonomous_tower_life.py --root "$FOUNDER" --tower "$TOWER" \
  --exe "$PWD/build-final/minimus-lifecycle" --out "$EVIDENCE/paired" \
  --expression-assembly --cycles 24 >"$EVIDENCE/paired.json"
```

For each controlled arm, copy the untouched `paired/off/same-input-topic/native.sqlite3` into a different empty test directory. Run `python question_fixture.py EXE COPY minimus-autonomous-life "$EVIDENCE/paired/source.key" ARM` where ARM=0 (no quiet) or ARM=1 (quiet with new eligibility). Do not run these constructed, signed questions in the production cartridge or publish the fixture's scratch files, key, or SQLite stores. The naturally generated repeat test and the explicitly controlled new-question test are separate.

A third controlled binary built from the exact preceding patch also withheld the line and preserved both questions when policy chose defer. It used the same initial cartridge fingerprint. This verifies the candidate did not regress that negative case. Independently started runs can assign different receipt IDs to the constructed turns; the cloned input fingerprint, utterance text and scripted inputs were matched.

The rerun of the original natural continuation passed the seven-arm sham/restored checks. In the lineage that actually conversed, four of four repeat-only conversations completed with no written emission or self-hearing in the quiet arm, while both comparison arms wrote four lines each. The second lineage again supplied no repeat-conversation opportunities. The GCC run reported 68 Mnemosyne checks and 36 plus 32 P5/P6 variant checks. Clang and natural new-question delivery remain unqualified.

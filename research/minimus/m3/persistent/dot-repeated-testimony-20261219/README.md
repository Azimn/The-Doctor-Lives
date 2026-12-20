# MINIMUS: retain the evidence for a delivered rejoinder

Dec 19, 2026 Central. Isolated native game runtime experiment downstream of `c24974047bfa5f7f6a664bd90c7351e2a92b53e8`. Pinned native base `Azimn/The-Doctor-Lives@a6a8d45d022be7a53f838b3b3c4344dd91c212be`, Tower `Azimn/Septimus---Web-Sim@2e2ffb0658dea77da4b6cece1b783ad236bf30ff` and founder `Azimn/The-Doctor-Lives@5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`. No campaign merge, voice or production change.

At the opt-in `expression_prepare_conversation` boundary in `certified_situated.h`, add `grounded_visitor` to the existing public intention, in the same sealed preparation transaction as the outgoing bytes. It carries the selected memory ID, event ID and source tick, labeling the authority lexical only and testimony unverified. No visitor text is copied into the intention. Other intents remain unchanged. The existing authoritative record, digest, authentication and admission paths remain intact. Remove an unsupported honorific from the authored line rather than turn an assumption into characterization.

Repeat the original four matched branches in each of two continuations. Require actual written acknowledgement and owned self-hearing, then follow four fresh native processes beyond the successful topical turn with no injected visitor, question, move or response. Record separate action, dialogue, custody and repetition outcomes. No future silence, timing change, or quality credit is inferred from a test window.

## Repeat from the pinned native base

Apply `guarded.patch` in the native repository (it includes prior diagnostic edits). From `research/minimus/runtime`, with the SQLite 3.55.0 headers and system PCRE2:

```sh
make -s CC=gcc PCRE2_MODE=system BUILD_DIR=build-rejoinder-guard \
  CPPFLAGS="-I$SQLITE_HEADERS -DMINIMUS_EXPERIMENT_P4_EXPRESSION -DMINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION" \
  SQLITE_LIBS=-l:libsqlite3.so.0 all mnemosyne-controls
MINIMUS_MATCHED_CYCLE3=1 MINIMUS_MATCHED_VISITOR=1 MINIMUS_TEST_EARLY_DELIVERY=1 \
MINIMUS_TEST_VISITOR_LEXICAL=1 MINIMUS_TEST_VISITOR_LEXICAL_EXPECT=1 MINIMUS_TEST_SECOND_VISIT=1 \
MINIMUS_TEST_REJOINDER_NEXT=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 \
python test_autonomous_tower_life.py --root "$FOUNDER" --tower "$TOWER" \
  --exe "$PWD/build-rejoinder-guard/minimus-lifecycle" --out "$EVIDENCE/paired" \
  --expression-assembly --cycles 24 >"$EVIDENCE/paired.json"
python verify.py "$EVIDENCE"
python verify_guard.py "$EVIDENCE"
```

`verify.py` opens cartridges read-only and compares the actual selected source against the receipt after acknowledgement and later process restarts. It checks that a source-specific public reply is not an invented incoming question. Only the synthetic simulation witness and outputs are published; no cartridge, credential or local secret is included.

## Repetition test

A preliminary native continuation exposed the actual failure: a fresh attributed event repeated the **same statement**, so a new receipt ID passed the age guard even though there was nothing new to answer. The patch adds optional `MINIMUS_EXPERIMENT_TOWER_REJOINDER_DEDUP=1`. It checks an earlier acknowledged local written emission, owned self-hearing and source, the persisted topical witness, exact attributed text, and a 24-tick window. It does not suppress all comments about coal or equate another actor's statement with Rosa's. It affects only eligibility of the one experimental authored reply; there is no claim that the legacy greeting fallback is good dialogue.

The final harness creates two forks from each verified **post-delivery** state. Run the same four subsequent native wakes with and without the guard. Compare actual selected action, exact selected text, distinct event IDs, and acknowledged bytes. The new guard is opt-in and absent from standard builds. The pinned [Tower provider's address function](https://github.com/Azimn/Septimus---Web-Sim/blob/2e2ffb0658dea77da4b6cece1b783ad236bf30ff/src/social.js#L157-L173) also has other naturally produced statements for established and new contacts. Those are separate held-out cases for a next pass, not part of this test.

## What changed, and what did not

The initial authored response was acknowledged in both feature lineages. The receipt pointed back to Rosa's exact attributed event and survived the continuation. Neither the six initial comparison arms nor later generic replies gained topical custody. In the lineage that kept choosing conversation, four different source IDs all carried the same statement. Without the guard, Pretorius delivered the same coal rejoinder four more times. With it, zero of four delivered the rejoinder again, and the selected action still was conversation on every wake. The other lineage chose four non-speaking actions with the guard off or on, so it provides no additional positive repetition trials.

The same generic greeting then repeated in all four guarded conversations. The guard protects a once-appropriate answer; it does not solve what Pretorius should do when a familiar visitor supplies no new content. That is the next selection problem. Hold out the provider's other two real replies and compare a deliberate no-new-grounded-reply path, not more canned greetings. The 68 GCC native Mnemosyne checks passed; no Clang or human voice result is implied.

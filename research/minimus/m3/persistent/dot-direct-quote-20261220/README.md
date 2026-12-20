# MINIMUS: recognize a direct question inside the Tower's speech envelope

Dec 20, 2026 Central. Experimental research only. The active campaign is untouched.

The previous mixed case acquired a question but chose to defer it. This run found a separate failure before that decision: the [pinned Tower provider](https://github.com/Azimn/Septimus---Web-Sim/blob/2e2ffb0658dea77da4b6cece1b783ad236bf30ff/src/doctor_world_port.js#L91) represents speech as an attributed outer quotation. The generic lexer treated the whole envelope as quoted material, so the direct question never reached Expression. Stripping arbitrary quotes would be worse. The repair recognizes only the exact authenticated Tower speech envelope with its matching actor. Under the opt-in flag it projects one clean inner question, rebases its byte span to the original text, and preserves the original digest and source. It leaves quoted questions within that question, compound text and statements on the existing path. The renderer matches the same supported condition questions in both the older colon format and the Tower's attributed format.

## Results

From a real acknowledged Tower checkpoint, the signed controlled Henry case with the outer envelope produced no question intention with the new flag off. With it on, the native policy independently selected `consider_reply`; the exact written sink received **“No, I am not tired.”** after an independently acquired negative fatigue observation. His question stayed open before delivery and closed only on the valid receipt; the competing Rosa question stayed open. A wrong acknowledgment was refused, a cold retry returned the same receipt without another self-hearing, and the selected question's byte span was verified. In a matched negative control, Henry relaying an inner quotation of Rosa's question created no question intention.

Legacy-envelope controls from the same initial fingerprint delivered an explicit uncertainty reply about a sealed flask, and opposite grounded answers to the same fatigue question under opposing observations. They closed only Henry's intended record. Rosa's deferred control did not close her question. The unknown-flask reply is not counted as factual knowledge.

These are controlled source inputs and a signed feasible conversation offer, with real native acquisition, policy, writing, and receipt processing. The provider source defines the envelope but was not made to generate the test question, and Henry's framing stands in for that format. This is not evidence of natural dialogue or a positive same-speaker question plus repeated testimony in the original provider. No change was made to the separate deferred response policy.

## Historical check

[Weizenbaum's ELIZA paper](https://courses.cs.umbc.edu/331/papers/eliza.html) separates text decomposition and response reassembly. That division is useful here: parse the authenticated envelope as framing, not evidence of an answer; only the grounded bodily observation determines the content. Its content-free fallback is not an appropriate substitute for a genuine unresolved question. [The AIML Foundation's draft 2.0 specification](https://github.com/AIML-Foundation/AIML-2.0-Spec/blob/master/aiml.md) similarly makes prior emitted content explicit context. This experiment is stricter: no new self-heard memory or closed question before the real sink acknowledgment. No historical rules or text were imported.

## Reproduce

Pinned native base a6a8d45d022be7a53f838b3b3c4344dd91c212be, founder 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0 and Tower 2e2ffb0658dea77da4b6cece1b783ad236bf30ff. Apply the cumulative patch at the native root. Build with SQLite 3.55.0 headers and system PCRE2. From research/minimus/runtime:

```sh
make -s CC=gcc PCRE2_MODE=system BUILD_DIR=build-outer \
  CPPFLAGS="-I$SQLITE_HEADERS -DMINIMUS_EXPERIMENT_P4_EXPRESSION -DMINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION" \
  SQLITE_LIBS=-l:libsqlite3.so.0 all mnemosyne-controls
MINIMUS_EXPERIMENT_TOWER_DIRECT_QUOTE_QUESTION=1 \
MINIMUS_MATCHED_CYCLE3=1 MINIMUS_MATCHED_VISITOR=1 MINIMUS_TEST_EARLY_DELIVERY=1 \
MINIMUS_TEST_VISITOR_LEXICAL=1 MINIMUS_TEST_VISITOR_LEXICAL_EXPECT=1 MINIMUS_TEST_SECOND_VISIT=1 \
MINIMUS_TEST_REJOINDER_NEXT=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 \
python test_autonomous_tower_life.py --root "$FOUNDER" --tower "$TOWER" \
  --exe "$PWD/build-outer/minimus-lifecycle" --out "$EVIDENCE/paired" \
  --expression-assembly --cycles 24 >"$EVIDENCE/paired.json"
python "$EVIDENCE/verify_natural.py" "$EVIDENCE/paired.json" "$EVIDENCE/paired"
bash "$EVIDENCE/wrapper_trials.sh" "$EVIDENCE/paired" "$EVIDENCE/two_speaker_check.py" \
  "$PWD/build-outer/minimus-lifecycle" "$EVIDENCE/wrappers"
bash "$EVIDENCE/run_trials.sh" "$EVIDENCE/paired" "$EVIDENCE/two_speaker_check.py" \
  "$PWD/build-outer/minimus-lifecycle" "$EVIDENCE/legacy"
```

Only test inputs and results are published. The controlled fixtures generate scratch transcripts and state files; never publish those cartridges, source keys or token files. No Clang test, external listener, or voice evaluation was run.

The same-snapshot envelope comparison also rejected one compound question and one envelope that named Rosa while the authenticated actor was Henry. At the component level, 35 lexical structures and 9 refusal controls passed, along with 18 scoped eligibility and 58 reply-custody controls.

Next qualification: introduce a question through a real interactive source adapter instead of the controlled signer, and interleave it with repeated testimony from the same visitor. Keep question eligibility, wrong-speaker refusal, independent condition evidence, exact bytes, and durable closure as separate gates.

The final flag-on 24-cycle native rerun preserved all seven matched policy arms and exact sham/restored equivalence. All four naturally recurring testimony conversations still completed with zero extra written emissions or self-hearings under the quiet guard; the original comparison arms emitted four replies apiece. The GCC build preserved 68 Mnemosyne integration checks and 36 and 32 P5/P6 variant checks.

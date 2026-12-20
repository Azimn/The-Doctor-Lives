# Bring actual Tower visitor speech into MINIMUS's lexical record
Base `a6a8d45d022be7a53f838b3b3c4344dd91c212be`. Tower provider
`Azimn/Septimus---Web-Sim@2e2ffb0658dea77da4b6cece1b783ad236bf30ff`.
Founder `Azimn/The-Doctor-Lives@5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`.
Uses the earlier matched native early-delivery diagnostic (published at
`449b8a2aed1a7c393c921e8aba0970a383680325`) as a control.

The lexical-ingress gate knew the older “I hear ACTOR say:” form, but the
actual Tower serializes Rosa's current words in a different first-person
quotation. Under a test compile flag, record the exact provider rendering
when the already-authenticated actor and exact quotation boundary match.
The scanner keeps the content quoted. It does not turn this into a reply
obligation, modify a visitor's line, or change who said what.

The test follows autonomous reservation through actual first written delivery
and a fresh process finishes admitting the real Tower outcome. The provider
then produces Rosa's own scripted merchant declaration. It is not a human
turn, never a question, and was not seeded as an input. This checks the
ingress seam, not conversational naturalness, second written delivery or voice.

## Run
Apply `trace.patch` to the pinned base with `git apply`. Build `all
mnemosyne-controls` with GCC and SQLite 3.55.0 headers at an explicit
`-I` path, system PCRE2 and `SQLITE_LIBS=-l:libsqlite3.so.0`. Set
`-DMINIMUS_EXPERIMENT_P4_EXPRESSION` in both builds and
`-DMINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION` only in treatment.
Use different `BUILD_DIR` values.

Invoke `test_autonomous_tower_life.py --root "$REFERENCE" --tower "$TOWER"
--exe "$EXE" --out "$FRESH_OUTPUT" --expression-assembly --cycles 24`
with `MINIMUS_MATCHED_CYCLE3=1 MINIMUS_MATCHED_VISITOR=1
MINIMUS_TEST_EARLY_DELIVERY=1 MINIMUS_TEST_VISITOR_LEXICAL=1
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0`; add
`MINIMUS_TEST_VISITOR_LEXICAL_EXPECT=1` only in treatment. Redirect
to the paired evidence files and run `python reduce.py baseline.json treatment.json`.
Run `python projection_controls.py /path/to/runtime` for the compiled scope,
actor and quotation controls.

Next: if an authorized provider exposes actual attributed questions as typed
turn events, bind those signed events to the preceding acknowledged delivery
and check second-turn selection. Do not simply strip these quotation marks
or promote every quoted question to a direct request.

Result: across seven matched arms all choices and first deliveries were unchanged. The three conversation arms each recorded Rosa’s same actual merchant declaration as witnessed memory in both builds. Its lexical record was absent in all three controls and present in all three treatments. No reply intent was generated. Both native builds passed 68 Mnemosyne checks; 25 separate lexical boundary assertions passed. No campaign merge.

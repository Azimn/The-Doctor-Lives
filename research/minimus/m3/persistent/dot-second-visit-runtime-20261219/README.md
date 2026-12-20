# What Pretorius actually does after Rosa answers
Native MINIMUS base: `a6a8d45d022be7a53f838b3b3c4344dd91c212be`.
Pinned Tower provider: `Azimn/Septimus---Web-Sim@2e2ffb0658dea77da4b6cece1b783ad236bf30ff`.
Founder reference: `Azimn/The-Doctor-Lives@5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`.
Extends the verified lexical provenance experiment `58bc3306d4ae009de2bb54cfb339e278cab0c7d6`.

The prior experiment stopped right after the first delivery and Rosa's scripted
merchant declaration. Continue the same real cartridge and world in fresh
host processes. The two extended arms independently selected the first
conversation without forcing it. Rosa is not repositioned, given a new line,
or held in place after the first encounter. No selected action or incoming
question is supplied. At each later wake record whether conversation is offered
and what actually happens. Stop on the first second conversation or 12 extra wakes.
For any second conversation, verify exact written bytes, acknowledgment, and
owned self-hearing. Acknowledging a second line is not the same thing as answering
Rosa's specific declaration; the report distinguishes them.

Apply `continuation.patch` to the pinned base. Build in
`research/minimus/runtime` with GCC, system PCRE2, SQLite 3.55.0 headers and
`SQLITE_LIBS=-l:libsqlite3.so.0`, adding
`-DMINIMUS_EXPERIMENT_P4_EXPRESSION -DMINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION`
to CPPFLAGS. Run the same `test_autonomous_tower_life.py --expression-assembly
--cycles 24` entry point with `--root`, `--tower`, `--exe`, `--out` supplied
as in the earlier diagnostic. Set all six flags below to 1:
`MINIMUS_MATCHED_CYCLE3`, `MINIMUS_MATCHED_VISITOR`,
`MINIMUS_TEST_EARLY_DELIVERY`, `MINIMUS_TEST_VISITOR_LEXICAL`,
`MINIMUS_TEST_VISITOR_LEXICAL_EXPECT`, `MINIMUS_TEST_SECOND_VISIT`.
Use `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0`.
Redirect to raw.json and run `python reduce.py raw.json`.

This is a native written runtime diagnostic, not a human visitor, voice test,
two independent full conversational qualification cohorts, or an active campaign deployment.

## Verified outcome
Both extended arms autonomously selected another conversation on the very next
wake with Rosa offered. The same generic written line was delivered in both:
“Good day. I am glad to have another opportunity to talk.” It had real sink
acknowledgment and owned self-hearing, but did not answer her proposition.
The read-only `audit_followup.py` checks each resulting cartridge and found
the selected memory was “I spoke with Rosa Brandl.”, not the lexically indexed
merchant declaration. The policy treated neither as verified statement truth.
This isolates a candidate-selection seam before wording: prefer the exact
same-speaker sourced statement over a generic encounter summary when the goal
is a relevant follow-up, and run a matched lesion to separate selection from
generation. No authored incoming question, no new visitor control, no merge.
All 68 native Mnemosyne checks passed before the diagnostic.

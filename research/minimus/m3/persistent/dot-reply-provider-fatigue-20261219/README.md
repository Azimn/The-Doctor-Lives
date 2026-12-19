# Native reply grounding: actual Tower severe-fatigue wording
MINIMUS base: `a6a8d45d022be7a53f838b3b3c4344dd91c212be`. Physical source: `Azimn/Septimus---Web-Sim` at `2e2ffb0658dea77da4b6cece1b783ad236bf30ff`, `src/doctor_world_port.js`. This is a separate research patch. It does not modify the campaign or the qualified Pretorius 2015 dialogue donor.

The provider itself emits “I feel worn out and find it hard to concentrate.” when energy is below 30. The native paired-question reply did not recognize that exact sentence: energy 29 caused uncertainty, but 30 and 59 correctly answered “Yes, I am tired.” The unpatched helper also answered “No, I am not tired.” when the real severe sentence was followed by a contradictory controlled sentence. The patch admits only the provider's complete severe clause in both branches of fatigue evidence, preserving rejection of reported speech, hypothetical wording and contradiction.

`observe.cjs` executes genuine provider observation at four staged energy levels with Rosa co-present, without producing or altering any visitor turn. `extend.py` copies the repository custody test harness and feeds in these actual provider observations and three negative controls. The C99 helper and custody implementation run against intentionally constructed SQLite question/observation receipts. This is not an authenticated second visitor encounter. Camera/audio, human conversation and the full-organ gate remain unqualified.

Results: old 69/71, patched 71/71. At energy 29 the known-source visitor question now receives a grounded answer and ACK closes Rosa’s question only; the separately owned Henry question remains open. The contradictory fixture abstains. At 60 the absence of a fatigue marker still does not establish a negative answer.

Historical calibration: [ChatScript's pinned advanced manual](https://github.com/ChatScript/ChatScript/blob/9f5eec4736ba22bd992a6498c1e0052e2a795125/WIKI/ChatScript-Advanced-User-Manual.md) describes rejoinders after emitted rules; [the pinned ALICE corpus](https://github.com/drwallace/aiml-en-us-foundation-alice/blob/06bf75be7749424de9a3239958cca8e3fe2340eb/that.aiml) constrains elliptical answers by the bot's prior utterance; [RFC 439](https://www.rfc-editor.org/rfc/rfc439) provides a dialogue control for drifting exchanges. Here the existing named visitor question and custody are kept intact; only the current observable evidence is repaired. No donor phrases or code were imported, and no film playback or voice judgment is claimed.

## Reproduce
With the two pinned checkouts, copy the evidence files to a scratch directory, put SQLite headers in `include/` there, and run:

```sh
node observe.cjs /path/to/Septimus---Web-Sim > observations.json
cp /path/to/The-Doctor-Lives/research/minimus/runtime/test_reply_custody.py probe.py
python extend.py probe.py observations.json
python probe.py /path/to/runtime/certified_situated.h --helper /path/to/runtime/certified_reply.h
```

The old test exits 1 with the two documented failures. From the project root apply `git apply /path/to/reply.patch` and rerun. Native build used GCC and system SQLite plus pinned SQLite 3.55.0 headers; Clang not available on this worker. Next: admit a genuine visitor question after an actual delivered first turn and observe autonomous second delivery without forcing conversation.

Build: all 68 native Mnemosyne checks passed. The campaign branch remains untouched.

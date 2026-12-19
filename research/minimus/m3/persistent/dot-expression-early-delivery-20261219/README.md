# Early visitor: reserve, dispatch, and cold recovery
Pinned campaign base: The-Doctor-Lives `a6a8d45d022be7a53f838b3b3c4344dd91c212be`.
Pinned physical provider: Septimus---Web-Sim `2e2ffb0658dea77da4b6cece1b783ad236bf30ff`.
Founder/runtime reference: The-Doctor-Lives `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`.

Applied the earlier cycle-3 observation/reservation diagnostic, then ran each matching reserved action through the real Tower provider in a separate process. The installer changes only initial world presence for existing Rosa, not needs, cognitive state, dialogue policy, listener turns, or event history. A single genuine observed world checkpoint seeds each of the seven treatment arms. Continued through a second fresh dispatch process, requiring the physical cadence and written emission cardinality to remain unchanged. The provider may close an already completed action on restart instead of replaying an in-flight pulse; the raw trace distinguishes these outcomes.

For any selected conversation, assert one exact written transcript, acknowledged sink custody, and one corresponding owned, nonexternal lived memory. Other actions must write no line or dialogue receipt. This exercises one written first contact and journal reconciliation, not a listener reply, acoustic output, independent quality rating, or full organ qualification. No campaign or donor configuration was changed. Verification uses GCC; Clang is unavailable for this wake.

A separate bounded regression, `sink-boundary.cjs`, runs the exact pinned JS sink function in fresh Node processes on real temporary files. A test double is used only in that separate regression for the native acknowledgment boundary. It checks restart, refusal, and conflicting prior content, including that refusal can leave a known durable line for retry, without claiming native recovery for the injected exit.

## Reproduce
Check out the pinned base and run `git apply /absolute/path/delivery.patch`. In `research/minimus/runtime`:

```sh
make CC=gcc PCRE2_MODE=system CPPFLAGS="-I$SQLITE_HEADERS -DMINIMUS_EXPERIMENT_P4_EXPRESSION" SQLITE_LIBS=-l:libsqlite3.so.0 all mnemosyne-controls
MINIMUS_MATCHED_CYCLE3=1 MINIMUS_MATCHED_VISITOR=1 MINIMUS_TEST_EARLY_DELIVERY=1 \
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 \
  python test_autonomous_tower_life.py --root "$FOUNDER_REFERENCE" --tower "$TOWER" \
  --exe "$PWD/build/minimus-lifecycle" --out "$EMPTY_TARGET" --expression-assembly --cycles 24 >raw.json
python "$EVIDENCE/reduce.py" raw.json
node "$EVIDENCE/sink-boundary.cjs" tower_provider/tower_lifecycle.js
```

## Result
All 7 independent reservations dispatched the actual selected action and resolved the pending terminal action on cold restart with no duplicate pulse or delivery. Three arms wrote the exact same acknowledged question, “Good day. What brings you to the tower today?”: P4 off, identity only, and both factors removed. Full, sham and restored moved to the bedchamber; rehearsal only chose reading. All four non-conversation arms wrote nothing. All 68 native Mnemosyne checks and all 9 host sink-boundary processes passed. The separate mocked boundary probe's production function is from the pinned base, Git blob b6523400a8b24e4a8db44414bc85f04d2c74c058.

An initial regression incorrectly expected a repeated dispatch to always return a pulse receipt; reconciliation legitimately closed an already-terminal action. Another run found no emissions table before any utterance, which now counts as empty rather than failure. The checked procedure handles both states without relaxing no-duplicate verification. Next, follow an accepted visitor turn after the exact written first contact and test recipient-grounded second delivery without forcing the action.

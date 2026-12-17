# Pending visitor questions across native wakes

This is a certified laboratory continuity test, not a Tower dialogue demo. The inputs are written, explicitly labeled test dialogue delivered through enrolled auditory and visual lab fixture sources, not actual human speech or authored Tower testimony. There are no model calls. Every query, heartbeat, and acquisition launches the executable against the saved cartridge in a fresh process.

1. Start from the same certified founder as the existing waking suite. Admit Rosa's and Henry's questions independently via the authenticated lab path.
2. Run three actual native scheduler ticks and one unrelated visual acquisition. First verify that a quiet-only heartbeat refuses this state without mutation. After each stage check that both actor-specific opportunities retain their exact text, source, event, and policy.
3. Admit a fresh Henry question with exactly the same words as Rosa's pending question. Verify that the two pending entries have distinct event IDs, that Rosa's entry is unchanged, and that the native engine did not deliver anything. The read-only inspection is byte-preserving and grants no delivery authority.

Run from `research/minimus/runtime` after building the normal and fault-test binaries with `make all controls`. Use the pinned 1.0 founder checkout and its documented Python dependencies:

```sh
python test_certified_waking.py --root /path/to/1.0   --exe build/minimus-lifecycle --fault build/minimus-lifecycle-fault   --out /path/to/new-output-directory
```

`expression-resume.json` is the observed native readback. This evidence does not establish live Tower ingress, recipient-bound reply delivery, or adaptive conversation. Existing runtime code and all release gates are unchanged.

## Additional observed boundary defect

The initial Henry variant used the single sentence `I hear Henry Frankenstein say: Have you seen Dr. Vale?`. Native inspection returned the entire first-person acquisition wrapper in the question span, not just the visitor's words. See `single-question-boundary.json`. Replacing that input with a matched two-sentence wrapper let the continuity comparison hold structure constant. The single-sentence defect remains open; do not treat the two-sentence pass as a fix. Before feeding such spans to a renderer, separate a verified acquisition wrapper from the utterance bytes and preserve their offsets and source.

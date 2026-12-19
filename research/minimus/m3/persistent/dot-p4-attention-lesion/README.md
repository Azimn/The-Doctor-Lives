# P4 matched attention lesion

Pins campaign `928402db5d82acbffee7bfd51a0a4ab9ae14045c`. Run from repository root:

    python3 research/minimus/m3/persistent/dot-p4-attention-lesion/replay.py research/minimus/runtime

The harness executes exact SQL literals extracted from the pinned C source: both contextual attention updates, 48-place activated rank, four-place selection, and P4's event/selection predicate. Identical savepoint restoration confirms repeated lesion and restored arms yield the same outputs. Seven checks passed against SQLite. No native code or campaign behavior changed.

| Fixture | Neither update | Identity balance only | Habituation only | Both |
|---|---|---|---|---|
| Founder score 1.35 | no lived source | lived selected | lived selected | lived selected |
| Founder score 1.65 | no lived source | no lived source | no lived source | lived selected |

All 52 founder fixtures are otherwise identical; the single lived row is scored 1.0. Fully cue-matched founder, owned concern and empty-query controls did not change. Selection did not admit a source with mismatched event text; a pre-filtered out-of-scope memory remained outside the shortlist.

This demonstrates a narrow mechanism under controlled scores, not why the [authentic run](https://github.com/Azimn/The-Doctor-Lives/actions/runs/50439539790) restored 23 reconstructions on both compilers. Graph and final action-cue bonuses are held neutral; ownership/admission tables and direct scores are fixtures. Passing the SQL predicate is not reconstructing a thought or validating its protected fingerprint. The next validation starts both arms from the same authentic checkpoint, keeping P4 on and changing only `PRETORIUS_EXPERIMENTAL_CONTEXT_ATTENTION_LESION=1`. Compare recovered source, first divergence and acquisition/Telos controls, not just totals. No extra CI dispatched in this run.

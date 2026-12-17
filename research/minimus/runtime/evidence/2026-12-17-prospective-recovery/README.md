# Native MINIMUS commitment recovery at the original Tower boundary

Reference comparison: certified Pretorius 1.0 `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0` has an independently executed owned-commitment scenario (intact rests, impaired goes to library). That is a choice-changing intervention. This test isolates a different requirement: whether a native commitment survives an interrupted fulfillment transaction and can be closed exactly once against a genuine world effect.

Native runtime `bb4b26478dffe2315700f91f9ec1762f3bfc06ce`; unchanged physical provider `Azimn/Septimus---Web-Sim@2e2ffb0658dea77da4b6cece1b783ad236bf30ff`. Use the existing authentic Tower workflow to build normal and fault binaries with `make all controls`. From the runtime directory, run:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
python test_autonomous_tower_life.py --root "$REFERENCE" --tower "$TOWER" --exe build/minimus-lifecycle --fault build/minimus-lifecycle-fault --out /tmp/prospective-fault --prospective-life --prospective-outcome-crash --cycles 16
```

Run without `--prospective-outcome-crash` for the ordinary control. As in the original test, starting physical fatigue is a documented fixture. No decisions or events are supplied by the test. The wrapper enables the existing fault hook only for the authenticated outcome child, and records exit 91. The production host intentionally strips the environment variable; earlier attempts that set it only on the host executed no fault and are not counted. No production code or behavior changed.

The comparison concerns the native sleep goal, not a verbatim repeat of the 1.0 rest scenario or a matched ownership lesion. It does not qualify every goal, naturalistic conversation, clocks, or an organ. The next parity step is the same behavioral choice test from an equally matched developed checkpoint with intact, impairment, sham and restored arms.

## Observed result

GCC C99, vendored static PCRE2, system SQLite 3.46.1 with available SQLite 3.50.4 header, Node 24.24.0. Uninterrupted and recovered arms produced identical 16 per-cycle decision/goal summaries and identical final summaries. The first linked sleep produced exactly one authentic source completion. After exit 91 the native goal was still open and the immediate policy still pending; cold replay closed that same goal and preserved the single original physical effect. Both arms continued through four subsequent cycles. One of two prospective goals closed; the other remained open and resumption after deferral was not observed within 16 cycles. See control.jsonl and fault.jsonl. No alternate compiler or release-wide claim.

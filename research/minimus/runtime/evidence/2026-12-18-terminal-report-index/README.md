# Index native outcome provenance without a new store

Parent is the isolated deferral-cache candidate `d937f3bd477f9b045475431cd93cd9db46ed844c`, whose campaign ancestor is `6cf3778903bcda29e2a05acb77a1675d27543a6e`. The shared ordered receipt stream drives Noesis development/procedure appraisal, Telos prospective appraisal and authored experience reporting.

SQLite was scanning the materialized reports for each terminal event. Simply marking the existing CTE `AS MATERIALIZED` did not change that behavior and produced no consistent gain; see `materialization-only.jsonl`. The candidate rebuilds the same report projection in a connection-local temporary table and indexes the source event reference. It deliberately does not make that reference unique, silently discard duplicate rows, or filter the source set before validation. Ordered rows, rank, archive boundaries, source linkage and structural refusal rules are unchanged. The temp table need not survive a wake and does not promote any receipt by its existence.

On GCC 14.2 strict C99 and native SQLite 3.46.1, all five tested history sizes and three samples per arm produced identical complete appraisal JSON on repeated synthetic read outcomes. The 2,048-episode median for `cp_assess` dropped from 2,916 to 2,495 CPU ms, about 14%. At 1,024 the median fell from 799 to 671 ms; on the smallest histories the difference was small relative to run-to-run noise. These are CPU measurements for a repeated synthetic history, not whole-brain latency or target hardware qualification. Other joins still dominate cost at scale.

Separately, Python's SQLite 3.55.0 showed the candidate using the explicit event index rather than scanning reports, and returned the exact ordered tuples in four controls: full history, latest receipt withheld from ownership, earlier wake, and blank prefix history via wake zero. This explains the planner change; native measurements above do not rely on the Python engine. Candidate passed 40 native prospective controls, 5 SQL revision controls, 1,500 original donor kernel comparisons, 15 reliability/procedure controls and 14 invalid transition controls.

```sh
make CC=gcc all controls prospective-controls
python test_prospective_revision.py
python test_tower_experience.py --root "$CERTIFIED"
python benchmark_prospective_deferral.py "$BASE_CONTROL" build/test-prospective-lifecycle --sizes 1 128 512 1024 2048
PRETORIUS_EXPERIMENTAL_PROSPECTIVE=1 build/test-prospective-lifecycle fixture.db 128
python inspect_terminal_join_plan.py fixture.db "$BASE_HEADER" certified_tower_experience.h --wake 258
```

The indexed and parent runtimes each completed 24 native cold-replay Tower cycles on the pinned provider `2e2ffb0658dea77da4b6cece1b783ad236bf30ff` and certified subject `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`. They chose the same actions, with four goals formed, three closed, and one remaining. Independently initialized stores differ in IDs and some scores (80 offer scores differed up to .000012715); this is not an exact-state comparison. From a byte-matched follow-up after one verified acquisition, the baseline and candidate both selected the kitchen and produced the exact full policy audit, including three live candidates and an owned goal deferred as unavailable. That comparison stops before dispatch. See `matched-reserve.json`. No gate or campaign update and no operational claim beyond the tested receipts.

Reproduce the physical paths with `test_autonomous_tower_life.py --root "$CERTIFIED" --tower "$TOWER" --exe "$ENGINE" --out "$RUN" --cycles 24 --prospective-life` in each lane. Use `compare_prospective_trajectories.py` with the two databases and `--count 24`, and `verify_prospective_matched_reserve.py "$RUN" "$TOWER" "$BASE_ENGINE" "$ENGINE"` for the observed fork.

# Avoid repeating the same Telos deferral query

Baseline `6cf3778903bcda29e2a05acb77a1675d27543a6e`. Telos queried garden and destination recency for every otherwise eligible historical action, even when many receipts repeated the same action in the same room. A 75-byte array scoped to one appraisal now remembers the existing deferral result for each room/action. It is discarded after the appraisal; new evidence at the next wake is evaluated normally. Full receipt validation, candidate ordering, candidate scores, history and custody are unchanged. No cache is written to SQLite, and no settings or rollout gates are changed.

Both builds passed all 40 native lifecycle assertions, including the replenishment lesion/restoration, ownership filtering, rollback, cold closure, competing goals and exact replay. Candidate passed the five existing SQL revision tests.

The benchmark uses the exact native SQL and canonical-shaped repeated read outcomes, not a simulated implementation of its SQL. The benchmark timer measures only `cp_assess` CPU time, excluding process launch, fixture insertion and initial ownership setup. It is not a whole-brain resource result. SQLite 3.46.1 / GCC 14.2 strict C99 on the cloud runner. Each pair uses fresh native processes, a fresh SQLite fixture, and matched builds. The code compares all emitted appraisal fields and requires the newest eligible source. Suggested dynamic alternatives, mobile devices and worst-case mixed stores were not profiled.

```sh
# Install existing build prerequisites; run from the candidate runtime.
# Copy only the revised test harness to a separate exact baseline checkout.
make CC=gcc all controls prospective-controls
python test_prospective_revision.py
python benchmark_prospective_deferral.py /path/to/baseline/build/test-prospective-lifecycle build/test-prospective-lifecycle
```

| Prior terminal episodes | Baseline median CPU ms | Candidate median CPU ms |
| ---: | ---: | ---: |
| 1 | 3.193 | 2.360 |
| 16 | 15.151 | 3.733 |
| 128 | 278.204 | 17.518 |
| 512 | 6207.800 | 210.564 |
| 1024 | 23558.114 | 792.844 |

All five sizes and all three repetitions per arm returned exactly the same appraisal. On this intentionally repetitive stress fixture, the upper-end median was about 30 times faster. Do not extrapolate this to ordinary play or claim a sublinear whole-brain growth curve: verified stream scanning and other joins still execute.

## Provider runs

Both builds ran 40 staged prospective cycles on the original certified subject (`5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`) and genuine Tower provider (`2e2ffb0658dea77da4b6cece1b783ad236bf30ff`). Both verified 40 terminal outcomes, 40 cold reservation replays, seven opened goals, six closures, and two goals resumed after deferral. Actions, candidate tasks, prior policy IDs, deferral status, offer availability and durable goal rows matched. Separately initialized founders produce different memory IDs and scores; 77 offer scores differed, worst absolute difference (9.65e-6). Do not call these byte-matched trajectories or assign that score difference to the cache.

In addition, the end state of the candidate run was copied to a fresh fixture and a single real observation was acquired before forking two matching inputs. Baseline and candidate then produced exactly equal pending records and full policy audits. The chosen move to the library carried nonzero pressure from the remaining active reading goal. This last fork stops at reservation without dispatch, while genuine physical closures are covered in the 40-cycle paths.

```sh
# Use the same provider and subject for both lanes; place the named binaries
# from their respective build directories wherever convenient.
PYTHONPATH="$PWD:$PY_DEPS" python -u test_autonomous_tower_life.py --root "$CERTIFIED" --tower "$TOWER" --exe "$BASELINE" --out base-tower --cycles 40 --prospective-life
PYTHONPATH="$PWD:$PY_DEPS" python -u test_autonomous_tower_life.py --root "$CERTIFIED" --tower "$TOWER" --exe "$CANDIDATE" --out candidate-tower --cycles 40 --prospective-life
python compare_prospective_trajectories.py base-tower/native.sqlite3 candidate-tower/native.sqlite3 --count 40
python verify_prospective_matched_reserve.py candidate-tower "$TOWER" "$BASELINE" "$CANDIDATE"
```

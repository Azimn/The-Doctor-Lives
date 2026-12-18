# Native Telos from the unmodified founder, 64 decisions

Runtime base `6cf3778903bcda29e2a05acb77a1675d27543a6e`. Certified
reference `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`, original Tower
`2e2ffb0658dea77da4b6cece1b783ad236bf30ff`. Strict GCC 14.2 C99.
The only change to the runner is raising its command-line maximum from
40 to 64. Neither the native binary nor the original world code changed.

[Previous 40-cycle experiment](https://github.com/Azimn/The-Doctor-Lives/commit/3d7410028af8d6308831669f290f0253c3383b31)
observed zero goals from the unmodified founder, although staged fatigue
produced goals.
[Matched staged replay](https://github.com/Azimn/The-Doctor-Lives/commit/4deb8e18a843995830660680310901d4ec80920f)
established a causal scoring effect once. Here the follow-up asks whether a
longer run, including time after the first ordinary sleep and read, can form
or retain a goal from the unmodified founder. This extends one founder, not
the number of independently sampled founders.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
export PYTHONPATH="$PWD:${CERTIFIED_VENDOR:-}"
make all controls
python -m unittest test_audit_prospective_origin test_prospective_revision
python -u test_autonomous_tower_life.py --root "$CERTIFIED" --tower "$TOWER" \
  --exe build/minimus-lifecycle --out /tmp/natural-prospective \
  --natural --prospective-life --cycles 64
env -u PRETORIUS_EXPERIMENTAL_PROSPECTIVE python -u test_autonomous_tower_life.py \
  --root "$CERTIFIED" --tower "$TOWER" --exe build/minimus-lifecycle \
  --out /tmp/natural-default --natural --cycles 64
python audit_prospective_origin.py /tmp/natural-prospective/native.sqlite3
```

Both lanes start without staged fatigue, a supplied user goal, or an
operator-selected action. The prospective runner separates native reserve,
exact replay, and dispatch. The default uses ordinary single-cycle hosts.
Their timestamps and event IDs are not matched state, so their comparison
is descriptive. Only a replay from one acquired observation could isolate
the pressure term causally. The new read-only audit tracks each actual
persisted candidate and its supporting outcome memory, distinguishing
no proposal from an offered candidate losing appraisal. It does not
invent reasons for candidates absent from the persisted audit.

## Executed result

Both runs exited 0. The prospective lane made 64 native decisions with 64
verified terminal outcomes and 64 exact cold reservation replays. Across
64 decisions, 22 prospective candidate offers appeared at 15 decisions.
First candidate: decision 37, offering a return to the bedchamber to sleep
after the verified sleep at decision 35. The kitchen move won that decision.

First actual new goal: decision 48, return to the library to read, grounded
in the verified read at decision 40. It remained open and was deferred
across intervening actions, then fulfilled by the verified read at decision
61. Over the whole run, seven native prospective goals originated, six
closed on verified physical completion, one was still open, and one resumed
after deferral. Audited prospective pressure was nonzero at nine decisions.

The same-head default lane chose the exact same 64 actions and completed
all 64. Removing only the explicit prospective term in the read-only score
arithmetic did not identify any strict winner changes. This supports natural
origination, persistence, deferral and verified closure in one longer run.
It does not show that goal pressure changed any action in that ordinary
trajectory. The prior staged matched replay remains separate causal evidence.
Four new audit tests and five existing native SQL revision tests passed.

Next: retain the ordinary 64-cycle trajectory as a positive regression,
then sample a genuinely different unmodified starting checkpoint. Require
real alternative offers and a same-state intervention before claiming a
behavior change in ordinary life. No formal release or organ gate is promoted.

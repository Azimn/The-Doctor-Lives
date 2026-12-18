# Prospective Telos score-only replay at native Tower tick 86

Parent `3d7410028af8d6308831669f290f0253c3383b31`, with the campaign's
native runtime at `6cf3778903bcda29e2a05acb77a1675d27543a6e`. Certified
reference `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`, original provider
`2e2ffb0658dea77da4b6cece1b783ad236bf30ff`. Strict GCC 14.2 C99, Node
24.24, SQLite 3.55. Both executables from the same source.

Recreate the staged prospective prefix with the unchanged full Tower host.
Then admit one observation and clone the cartridge and original physical
world before the next decision. No operator presents a new goal, chooses
a candidate action, or modifies the signed observation. The seed uses the
existing low-energy founder fixture, so this is not a natural-founder result.

From the runtime directory, using the pinned checkouts and certified Python
dependencies:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
export PYTHONPATH="$PWD:${CERTIFIED_VENDOR:-}"
make all controls prospective-controls
python -m unittest test_audit_prospective_choice test_prospective_revision
python test_autonomous_tower_life.py --root "$CERTIFIED" --tower "$TOWER" \
  --exe build/minimus-lifecycle --out /tmp/telos-prefix \
  --prospective-life --cycles 33
python test_prospective_tower_lesion.py --tower "$TOWER" --seed /tmp/telos-prefix \
  --exe build/minimus-lifecycle --fault build/minimus-lifecycle-fault \
  --out /tmp/telos-replay
```

The intervention exists only in the fault-test binary, and subtracts the
explicit prospective term at the final score addition. The existing
indirect commitment scoring, the candidates, and goal custody all remain
intact. The audit continues to record the nominal prospective pressure even
on the lesion branch. The normal executable deliberately receives the
intervention environment variable as a negative control. Fault binary with
value zero is sham; unset is restoration. Fresh hosts reserve and deliver
through the real provider in all four branches.

## Results

The staged prefix completed all 33 physical activities and passed 33 cold
reservation replays. The four matched forks then all completed their actual
selected operation:

| Condition | Native selected action | Verified operation |
|---|---|---|
| Normal executable, intervention requested | move_kitchen | doctor_move |
| Fault executable, sham | move_kitchen | doctor_move |
| Fault executable, prospective score removed | meet_carrier | meet_carrier |
| Fault executable, score restored | move_kitchen | doctor_move |

Kitchen lost exactly 0.0343342705075417 in applied pressure. Its score fell
from 0.0809666373347304 to 0.0466323668271887, below the carrier's unchanged
0.0527314354623201. The other six offer scores were unchanged. Observation,
offer packet, offered actions, retrieval population, nominal goal links,
and non-prospective appraisals matched. All three intact dispatches recorded
the same signed outcome hash. The shared predecision brain and world were
not changed by the fork arms. Forty native prospective component checks,
five revision checks and four score-audit checks also passed.

This qualifies a causal role for the specific prospective contribution at
one staged decision from one founder. It is not a statement about the
unstaged baseline, general goal selection, the second arithmetic pivot,
live dialogue, or the completion of the full organ. It does not change
normal runtime behavior or any formal release gate.

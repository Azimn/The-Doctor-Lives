# Native Telos, starting-state sensitivity

Runtime parent: `6cf3778903bcda29e2a05acb77a1675d27543a6e`.
Certified subject: `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`.
Original Tower provider: `2e2ffb0658dea77da4b6cece1b783ad236bf30ff`.
GCC 14.2, Node v24.24.0, SQLite 3.55.0. No runtime change.
[Exact-head push CI](https://github.com/Azimn/The-Doctor-Lives/actions/runs/50238044209) independently passed its existing staged matrix.

From this runtime directory, with the two pinned checkouts, native build, and certified Python dependencies available:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
export PYTHONPATH="$PWD:${CERTIFIED_VENDOR:-}"
python -m unittest -v test_audit_prospective_choice test_prospective_revision
make CC=gcc prospective-controls
python -u test_autonomous_tower_life.py --root "$CERTIFIED" --tower "$TOWER" \
  --exe build/minimus-lifecycle --out /tmp/telos-staged --prospective-life --cycles 40
python -u test_autonomous_tower_life.py --root "$CERTIFIED" --tower "$TOWER" \
  --exe build/minimus-lifecycle --out /tmp/telos-unstaged --prospective-life --natural --cycles 40
env -u PRETORIUS_EXPERIMENTAL_PROSPECTIVE python -u test_autonomous_tower_life.py \
  --root "$CERTIFIED" --tower "$TOWER" --exe build/minimus-lifecycle \
  --out /tmp/telos-default --natural --cycles 40
python audit_prospective_choice.py /tmp/telos-staged/native.sqlite3
python audit_prospective_choice.py /tmp/telos-unstaged/native.sqlite3
```

The prospective runner separates reservation, replay and physical dispatch
across distinct invocations using the same cartridge and original world. Its
default start forces low energy and low hunger before native observation.
Combining `--natural` with `--prospective-life` skips that staging while keeping
the same prospective runner. The ordinary default lane uses the normal
single-cycle host path, without staged fatigue or the experimental flag.
The cross-lane comparisons describe these trajectories, not an isolated
same-snapshot causal test. Policy IDs are not used to match lanes.

The read-only audit independently reconstructs each recorded offer score,
then removes only the explicit prospective pressure term, keeping all other
logged terms fixed. Reported pivot points are arithmetic candidates for a
native matched-state lesion, not observed alternate choices. Ties at serialization
precision are reported separately. A completed commitment proves custody and
fulfillment, not that the pressure changed the chosen behavior.

## Executed results

- Staged run: exit 0, 40 cold reservation replays, seven goals originated,
  six closed against signed physical outcomes, two had a deferred period
  and subsequently resumed. Eleven decisions had nonzero prospective pressure.
- Unstaged prospective run: all 40 cycle assertions and natural outcome checks
  executed before the runner failed at the positive goal-origin gate
  (`No native prospective intention originated`). The read-only audit found
  zero nonzero prospective terms. This is an observed negative result, not a
  missing run or a general claim that native Telos cannot originate goals.
- Same-head default run: exit 0, all 40 actions completed, with sleep, a native
  dream and a verified recollection. Its 40 choices exactly matched the unstaged
  prospective run and the previous campaign-parent default run. Ordinary
  natural activity therefore did not exercise prospective goal pressure in this
  founder at this horizon. This is not an independent sample of founders.
- Of the 11 staged decisions with nonzero terms, two are arithmetic pivots:
  tick 86 `move_kitchen` vs `meet_carrier`, and tick 88 `move_library` vs `tea`.
  Use tick 86 first for a real sham/lesion/restore test: capture after native
  observation but before appraisal; remove only the recorded prospective score
  contribution; verify the same observation, other score terms, and custody
  state; require sham/restore equality. The current audit does not run that lesion.
- 40 native prospective component checks, five scoped revision tests, and
  four new audit tests passed. No change to experimental defaults, donor
  lifecycle, formal organ qualifications or release gates.

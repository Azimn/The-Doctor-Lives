# Native Telos: alternate founder appetite

This is a research harness change only. No native decision logic, default behavior, gates or certified source files changed.

- Runtime baseline: `6cf3778903bcda29e2a05acb77a1675d27543a6e`.
- Original certified subject reference: `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`.
- Original physical Tower provider: `2e2ffb0658dea77da4b6cece1b783ad236bf30ff`.
- Both lanes change only original founder hunger from 42 to 72, before the first observed state; energy stays at 78. No goal, memory, receipt or action is inserted. This is an alternate controlled starting condition, not a second naturally acquired checkpoint.
- The existing native provider handles action selection, real world advancement and signed physical completion. For the Telos lane, every reservation is replayed by a fresh process before physical dispatch, and the test checks the exact pending record and unchanged database digest.
- Positive apparatus checks: all 40 focused C99 lifecycle assertions and all five existing SQL revision tests; GCC 14.2.0.

From the runtime directory, build using the existing Makefile and follow the normal Tower dependencies setup. Use the same executable and physical provider for both lanes, with separate new output folders:
```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0
export PYTHONPATH="$PWD:$PY_DEPS"
make CC=gcc all prospective-controls
python test_prospective_revision.py
python -u test_autonomous_tower_life.py --root "$CERTIFIED" --tower "$TOWER" --exe build/minimus-lifecycle --out control --natural --hungry-founder --cycles 48
python -u test_autonomous_tower_life.py --root "$CERTIFIED" --tower "$TOWER" --exe build/minimus-lifecycle --out enabled --natural --hungry-founder --cycles 48 --prospective-life
python compare_telos_founder.py control enabled
```

## Observed

Both lanes exited 0, with 48 verified terminal physical outcomes each. The enabled lane replayed all 48 reservations from new processes and checked 253 offer appraisals. The two lanes exposed identical offer sets and selected the same actions at all 48 ordinals. No causal change to physical behavior was shown here.

With extra hunger, Telos produced its first candidate and opened its first goal at action 12 rather than the first opening at action 48 in the separate original-founder 64-cycle experiment. This time the goal was a return to the kitchen to eat, anchored to prior verified eating, not a return to the library to read. Origins at actions 12 and 43 both closed on actual eating at 13 and 44. The winning eating actions received prospective score increases of approximately .03651 and .03751, but the control selected them too. There were two durable completions versus zero prospective records in control, and no deferral or resumption in this alternate condition. This generalizes verified goal formation and closure to a second starting condition; it does not generalize natural choice influence, goal competition or organ completion.

`enabled.jsonl` is the full enabled stdout; `control-summary.jsonl` is the final four lines of control stdout; `comparison.json` is the read-only extraction of every choice and available offer plus goal counts.

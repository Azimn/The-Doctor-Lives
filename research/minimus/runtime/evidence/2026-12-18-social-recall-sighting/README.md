# Native encounter recall distinguishes presence from mention

Baseline: `6cf3778903bcda29e2a05acb77a1675d27543a6e` (campaign). Pinned physical Tower: `2e2ffb0658dea77da4b6cece1b783ad236bf30ff`. Pinned original subject: `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`.

Previously a freestanding actor name anywhere in the signed observation acted as a cue for an attributed encounter, including “I cannot see Rosa Brandl.” Matching now requires a complete first-person sighting sentence in the pinned Tower observation grammar, including the provider's actual Rosa and carrier suffixes. It still requires a prior owned, active, non-private social memory in the same epoch, an exact matching typed event and a one-tick admission request. The cue is contextual, not verification that anything a visitor said is true. This is not a parser for arbitrary prose or a new authority over which people are present.

The exact baseline failed the enhanced SQL test and failed the signed native regression after the positive arm passed. In the negative arm it wrote Rosa's prior memory ID where the policy audit should have recorded no co-situated source. The candidate passed both arms. Controlled Rosa and Henry turns were admitted by production native entry points from the same initial cartridge. Henry's newer utterance was not selected in the positive arm. Changing just the observation to the negative sentence removed the recall without changing the controlled offered action. This fixture deliberately supplied the same conversation offer in both arms to isolate the cue. Both candidate arms delivered the same generic fatigue greeting (Rosa's question had been deferred); neither claimed to answer her, and the colder exact ACK replay did not consume Henry's question. This is an improvement to source selection, not a measured improvement to dialogue or evidence of autonomous recollection.

Reproduce from the runtime directory with existing Tower dependencies (GCC 14.2 strict C99 in observed run):
```sh
make CC=gcc all controls
python test_situated_social_recall.py
PYTHONPATH="$PWD:$PY_DEPS" python -u test_native_tower_acquisition.py --root "$CERTIFIED" --tower "$TOWER" --exe build/minimus-lifecycle --fault build/minimus-lifecycle-fault --out candidate-run
```

Apply only the three updated test files to a copy of the baseline to reproduce the red result. Traceback path prefixes removed from archived logs. No campaign merge or gate promotion.

## Pinned-provider regression

The additional unstaged, 24-cycle candidate run exited 0, verifying 24 physical terminations and five authored written acknowledgments. The read-only policy trace contains eight grounded encounter cues, all from the live simulated provider's exact Rosa sighting sentence and all pointing to earlier owned encounters; some appeared in deliberation on walking turns and not just conversation. This test did not include actual input from a human visitor, a live carrier sighting, or matched causal action comparison. The carrier phrase is covered in the SQL control. No resource-performance or full Mnemosyne P5/P6 qualification claim.

```sh
PYTHONPATH="$PWD:$PY_DEPS" python -u test_autonomous_tower_life.py --root "$CERTIFIED" --tower "$TOWER" --exe build/minimus-lifecycle --out provider-run --natural --cycles 24
```

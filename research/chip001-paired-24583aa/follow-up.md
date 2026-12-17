# CHIP-001 verification at 329ef5a

All 15 GitHub checks completed successfully. The donor-installed subject-access
job 154132327879 executed the exact multiline two-turn regression twice,
both times with an explicit OK result. The general test jobs skipped that
donor-dependent test; the subject-access job did not. The dedicated speech
suite passed 12 tests, and the donor-installed full suite ran 959 tests
with 266 skips. This qualifies the fresh-state two-turn regression, not
the original matched Tower experiment or conversational quality.

Next experiment: replay all four archived Track B arms under strict and
candidate policies. Each uses a separate durable state, exact archived raw
outputs, real local_turn, one sink receipt and one source-bound memory per
turn. Historical strict deliveries are exact controls. No model inference.

CI uses fresh standalone states and does not advance the world. This is
not a reproduction of the original Tower checkpoint. For the original
checkpoint and between-visit advance, run from the qualified local WSL
environment with the original pinned Tower and Phantasmagorium donors:

```sh
python tools/chip001_replay.py /var/tmp/chip001-fresh-replay
python tools/chip001_replay.py /var/tmp/chip001-tower-replay --tower-base /path/to/original/acceptance-base
```

Use new output paths. The optional Tower run copies the seed, preserves its
configuration, invokes the original three-opportunity world runner after
turn two, and checks the seed file hashes. Confirm the original checkpoint
identity independently before claiming exact replication. The source
checkpoint and private trial directories are not included in CI artifacts.
Failure records must be retained; a failed arm stops without blocking other
arms. Neither replay measures fresh adaptive conversation.

CI log: https://github.com/Azimn/The-Doctor-Lives/actions/runs/50002617276/job/154132327879

# RT-N11 waking thought evidence (AS-004)

## Implementation and retained failures

Implementation [88d53a85](https://github.com/Azimn/The-Doctor-Lives/commit/88d53a85fadef15acc8d737102d5b2f16842b808) was red in [RT-N03 run 47008302943](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008302943). [GCC job 143919245797](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008302943/job/143919245797) failed during build at thought_lifecycle.h:48 with snprintf truncation: the tid[40] buffer needed tid[41] for the identifier and terminating NUL. [Clang job 143919246304](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008302943/job/143919246304) failed in the bridge differential on nested path_contributions_json floats; the comparator handled dicts and scalar floats but compared lists exactly.

Fix [fc1b9b68](https://github.com/Azimn/The-Doctor-Lives/commit/fc1b9b6806399ad2997c5e43b0d922d5e42aa1eb) changes tid[40] to tid[41] and adds list recursion to compare(), preserving list shape, ordering and existing scalar tolerances. The original failures remain part of the record.

## Observed qualification

[RT-N03 run 47008353439](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008353439) on the fix completed successfully on both compilers. The bridge report scope is `no_query_policy_scoring_and_native_waking_thought`. Values below come from the bridge summary in each linked job; the full report is retained in the corresponding artifact as `build/rt-n09-bridge-results/report.json`. Artifact contents were not independently downloaded for this record.

| Metric | [GCC job 143919418946](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008353439/job/143919418946) | [Clang job 143919419202](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008353439/job/143919419202) |
|---|---:|---:|
| Read-only bridge matched pairs | 5 | 5 |
| Named checks (including live thought and recovery) | 74 | 74 |
| Maximum absolute base-action-score error | 4.06335190494822e-09 | 4.06335190494822e-09 |
| Maximum absolute adjusted-action-score error | 3.9746579916233316e-09 | 3.9746579916233316e-09 |
| Maximum absolute state-pressure error | 4.06335190494822e-09 | 4.06335190494822e-09 |
| Peak RSS (KiB) | 9084 | 8952 |
| Lifecycle executable (bytes) | 337104 | 313744 |

[Brain-tests run 47008353531, job 143919417150](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008353531/job/143919417150) also succeeded, with optional-dependency skips recorded in the log. RSS refers to bridge subprocess measurements, not a full engine footprint. The reported error aggregates are bridge comparisons, not independent maximum errors across all thought audit leaves.

## Fidelity and controls

The [tested harness](https://github.com/Azimn/The-Doctor-Lives/blob/fc1b9b68/research/minimus/runtime/test_rt_n09_bridge.py) calls the original heartbeat on independently opened oracle cartridges. Native think-tick is the complementary branch where quiet heartbeat refuses: canonical time, needs, due commitments, retrieval, policy, actual first-person thought, selected nondream rehearsal, history, request receipt and custody are committed together. Deliberation does not advance the neural tick or change the neural envelope.

The policy_decisions neural_checkpoint_sha256 is the pre-thought native envelope hash, not the original NPZ file hash. The test asserts equality to the native pre-state checkpoint hash rather than the oracle's digest. Policy and retrieval-audit created_at timestamps are not cross-compared. Retrieval-audit state_digest_before/state_digest_after are checked for equality within the native operation, not against the oracle values. Decoded audit paths/configuration, selected records, thought wording, owned history and evolving needs, intentions and rehearsal are compared. Quiet-tick refusal, immutable cold retries and all four fault-injection controls (clock, thought, before commit and after commit) passed in the [GCC](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008353439/job/143919418946) and [Clang](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008353439/job/143919419202) jobs.

No physical-world authority, general query-triggered cognition, Tower-origin intention, full autonomous Noesis or formal milestone promotion.

## Reproduction

```sh
python test_rt_n09_bridge.py --root "$RUNNER_TEMP/original" --exe build/minimus-lifecycle --rt06 build/rt-n06-results --out build/rt-n09-bridge-results
```

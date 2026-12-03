# RT-N12 integrated waking scheduler evidence (AS-004)

## Failure history and implementation fix

Integration [dc6b6d32](https://github.com/Azimn/The-Doctor-Lives/commit/dc6b6d32) failed [RT-N03 run 47008674954](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008674954). The [GCC job 143920523984](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008674954/job/143920523984) stopped at the build with misleading-indentation diagnostics in thought_lifecycle.h; the [Clang job 143920523552](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008674954/job/143920523552) reached the bridge differential but live-run rejected the mixed case. Follow-up [581af87ae4](https://github.com/Azimn/The-Doctor-Lives/commit/581af87ae480209b3fbff205d5452c51fbe1937c) fixed compilation, but [run 47008850249](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008850249) remained red in both [GCC job 143921129045](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008850249/job/143921129045) and [Clang job 143921129517](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008850249/job/143921129517): live-run with prefix life, start tick 9 and count 4 returned exit code 2 with "native lifecycle rejected or commit uncertain; inspect/retry exact request". [Brain-tests run 47008850216, job 143921129577](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008850216/job/143921129577) passed on that head.

The fix [cc28cec4](https://github.com/Azimn/The-Doctor-Lives/commit/cc28cec4e3bb78440d3fbfadc5d5db588d24e8cf) resets only the named TEMP deliberation relations at bridge entry. The original individual thought command closed its connection after each operation; the scheduler retains a connection across committed ticks. SQLite TEMP tables survive COMMIT, causing CREATE TEMP TABLE to fail when the next deliberation reused that connection. Each new computation now discards the earlier scratch relations and reconstructs them from the current snapshot. The audit still consumes the current scratch results before commit. No main-schema writes are added, no receipts or canonical data are discarded, and no test assertion, tolerance or fixture is changed.

## Observed qualification

[RT-N03 matrix run 47012799184](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47012799184) succeeded on the exact fix commit. The bridge report retains the historical scope string `no_query_policy_scoring_and_native_waking_thought`. Values are transcribed from the bridge summary printed by each linked job; full reports are retained in CI artifacts as `build/rt-n09-bridge-results/report.json`. Artifact contents were not independently downloaded for this record.

| Metric | [GCC job 143934671743](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47012799184/job/143934671743) | [Clang job 143934671345](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47012799184/job/143934671345) |
|---|---:|---:|
| Read-only bridge matched pairs | 5 | 5 |
| Named checks, including mixed scheduler controls | 81 | 81 |
| Maximum absolute base-action-score error | 4.06335190494822e-09 | 4.06335190494822e-09 |
| Maximum absolute adjusted-action-score error | 3.9746579916233316e-09 | 3.9746579916233316e-09 |
| Maximum absolute state-pressure error | 4.06335190494822e-09 | 4.06335190494822e-09 |
| Peak RSS (KiB) | 9208 | 9024 |
| Lifecycle executable (bytes) | 345264 | 322000 |

[Brain-tests run 47012799256, job 143934671476](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47012799256/job/143934671476) succeeded: unittest reported Ran 952 tests and OK (skipped=307). The bridge numerical error and RSS measurements are from read-only scoring cases, not the mixed scheduler's own score or peak memory measurements.

## Mixed lifecycle and recovery

The unchanged [differential harness](https://github.com/Azimn/The-Doctor-Lives/blob/cc28cec4e3bb78440d3fbfadc5d5db588d24e8cf/research/minimus/runtime/test_rt_n09_bridge.py#L157-L194) establishes the following in both [GCC](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47012799184/job/143934671743) and [Clang](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47012799184/job/143934671345) jobs: a native run from waking tick 9 crosses the commitment deadline at tick 11, executes two quiet ticks followed by two deliberative ticks, and yields two actual thought, policy and retrieval-audit records. Original heartbeat produces two thoughts; authenticated history, memory rehearsal fields, physiology and commitments compare exactly. Exact retry returns the same aggregate receipt with unchanged logical state. A separate mixed run interrupted before the first thought commit preserves the two committed quiet ticks; retry completes the remaining two thought ticks and reaches tick 13. The existing individual-thought fault controls and quiet refusal remain in the suite.

The fidelity exclusions documented in [RT-N11 evidence](RT-N11-EVIDENCE.md) remain: native envelope digest rather than original NPZ digest in policy rows, timestamps and retrieval-audit digests not cross-compared with the oracle. The mixed-run test verifies evolving state and owned history; it is not a separate comparison of every policy score leaf on every mixed tick. No general query-triggered cognition, Tower motor or prospective intention authority, dream lifecycle, physical actions, complete independent individual or formal milestone promotion is claimed.

## Reproduction

After the existing founder generation, run the unmodified test with each compiler:

```sh
python test_rt_n09_bridge.py --root "$RUNNER_TEMP/original" --exe build/minimus-lifecycle --rt06 build/rt-n06-results --out build/rt-n09-bridge-results
```

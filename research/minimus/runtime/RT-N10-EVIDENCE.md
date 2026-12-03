# RT-N10 selection evidence (AS-004)

## Reference and scope

Tested implementation: [16dda790](https://github.com/Azimn/The-Doctor-Lives/commit/16dda790d4d6e22bebb0bf3ac7da66408d9b4b7d). The existing native `policy-bridge` is a read-only deliberation selection participant, not complete autonomous Noesis. It uses the existing recurrent readout, canonical conflict exclusion, dream accessibility, signed associative spreading, owned laboratory Telos intentions, policy-ranked candidates and selected memory IDs. Tower motor and prospective intention origins still fail closed. No thought admission, rehearsal, motor effect or retrieval audit is written by this command. The scratch relations are connection-local and introduce no persistent authority.

The pinned original oracle and comparisons are in [the tested harness](https://github.com/Azimn/The-Doctor-Lives/blob/16dda790/research/minimus/runtime/test_rt_n09_bridge.py). The bridge report labels its scope `no_query_policy_scoring_direct_retrieval_only`; that historical label is narrower than the exercised post-spreading retrieval and selection assertions. The successful jobs run the original scoring and retrieval functions, including the controlled signed owned graph, and compare ordered direct/post-spreading results, activation IDs, owned intentions, policy candidates and selected memories. Cases are due, concern, both, empty and owned-graph. Cartridge byte/logical immutability and deterministic replay, original neural-tick stability, quiet-trigger refusal and custody-tamper refusal are included.

## Observed qualification

[RT-N03 run 47007643965](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47007643965) completed successfully. Values below are independently transcribed from the bridge summary printed by each linked job. The report is retained as `build/rt-n09-bridge-results/report.json` in the corresponding CI artifact; artifact contents were not independently downloaded for this record.

| Metric | [GCC job 143916955966](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47007643965/job/143916955966) | [Clang job 143916956371](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47007643965/job/143916956371) |
|---|---:|---:|
| Matched pairs | 5 | 5 |
| Named checks | 38 | 38 |
| Maximum absolute base-action-score error | 4.223190214203143e-09 | 4.06335190494822e-09 |
| Maximum absolute adjusted-action-score error | 4.131007383390006e-09 | 3.9746579916233316e-09 |
| Maximum absolute state-pressure error | 4.223190214203143e-09 | 4.06335190494822e-09 |
| Peak RSS (KiB) | 9096 | 8920 |
| Lifecycle executable (bytes) | 329024 | 305360 |

The [brain-tests run 47007644043, job 143916957203](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47007644043/job/143916957203) also succeeded, with optional-dependency skips as recorded in its log. These resource measurements are for the scoped bridge subprocess and combined executable, not the complete individual. No formal milestone promotion.

## Reproduction

After the original founder generation, run the same pinned differential from the runtime directory with each compiler:

```sh
python test_rt_n09_bridge.py --root "$RUNNER_TEMP/original" --exe build/minimus-lifecycle --rt06 build/rt-n06-results --out build/rt-n09-bridge-results
```

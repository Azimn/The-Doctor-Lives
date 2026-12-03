# RT-N09 bridge evidence (AS-004)

Original oracle: bc8f1e085a8604e4c65a24c96090aa4cd2513f62. Original cognition.py 477–494 triggers think; 595–698 computes open terms, salience, direct and activated retrieval; 706–730 filters history (empty query produces no history candidates); 746–914 computes state policy; 1075–1087 retrieves, scores and selects. store.py 809–857 supplies active memory and canonical conflict suppression; dream_retention.py 1–24 supplies accessibility; neural.py 502–512 supplies the existing recurrent readout. tower_ipseity.py commitment_event supplies owned Telos provenance. Conclave drafts do not occur on this path and are not invoked.

Native composition: lifecycle checkpoint load, structural history/custody validation and hearing first-person prior-history check; existing scores() without modifying the substrate; read-only SQL direct retrieval, native salience/accessibility, no-query family pressure, per-family and aggregate clipping, normalization, stable argmax, exact audit vocabulary/config digest. No query makes relationship, commitment and autobiographical-history pressure zero in the original; no substitute score. Generic overdue commitments trigger evaluation but do not become owned intention text. Native Telos-origin commitments explicitly refused pending exact ownership reacquisition. Original history.py spreading_activation and cognition.py 661–698 post-spreading ranking and retrieval audit persistence are NOT implemented here: the no-query scoring path does not use the activated ranking, but downstream thought selection does. No heartbeat, decision persistence, neural tick advance, motor authority, general deliberation, milestone promotion or full runtime footprint claim.

Harness uses the developed RT-N06 founder and exact original think('heartbeat'), compares every score and audit field, stable tendency, read-only determinism, empty retrieval, no-trigger refusal and custody tamper refusal. Observed CI measurements are recorded below. Tolerance atol=2e-6, rtol=2e-5. Generic due fixture is not a verified Telos intention; the concern fixture exercises nonzero context pressure. Python only test driver/oracle.

Integration note: the candidate was authored at the requested pinned base; the branch advanced concurrently with two quiet-waking commits. A non-force merge retains those changes, including the unchanged quiet gate, and runs the combined matrix.

## Observed qualification

Candidate authored at pinned 1fc17eaf4a5e2ad9fffaa04325bc3fd2cdb85a8c in 6f3c1b38a25875741d758bcc794b22b2269a9d57. Combined tested commit 5d5edd08ce0048b079f334edd097235231aa286a. [CI matrix](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47007021059) completed successfully; [GCC job](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47007021059/job/143914775308), [Clang job](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47007021059/job/143914775065).

| Metric | GCC | Clang |
|---|---:|---:|
| Actual original think() matched pairs | 4 | 4 |
| Named checks | 15 | 15 |
| Max absolute base-action-score error | 4.06335190494822e-9 | 4.06335190494822e-9 |
| Max absolute adjusted-action-score error | 3.9746579916233316e-9 | 3.9746579916233316e-9 |
| Max absolute numeric state-pressure audit error | 4.06335190494822e-9 | 4.06335190494822e-9 |
| Peak RSS, KiB | 8816 | 8868 |
| Combined lifecycle executable bytes | 316272 | 292600 |
| Due case wall seconds / RSS KiB | 0.01 / 8684 | 0.02 / 8868 |
| Concern case wall seconds / RSS KiB | 0.02 / 8772 | 0.02 / 8764 |
| Combined case wall seconds / RSS KiB | 0.01 / 8816 | 0.02 / 8832 |
| Empty retrieval wall seconds / RSS KiB | 0.01 / 8344 | 0.02 / 8260 |

All 10 base and adjusted scores, all numeric audit fields and every nonnumeric audit field (configuration, ordered direct retrieval IDs, source IDs, selected tendency) were compared to the unmodified original for each case. The per-leaf absolute errors, case-specific tendencies and named checks are preserved in build/rt-n09-bridge-results/report.json in each compiler's CI artifact. Numeric threshold atol=2e-6, rtol=2e-5; all satisfied. No fabricated array step: both native file bytes and all logical rows unchanged, original neural tick unchanged, repeated cold calls identical. Empty active-memory set matched the original, including an empty direct retrieval ID list. No overdue commitment or open concern: fail-closed trigger refusal (direct original think could be invoked voluntarily, but original heartbeat would not invoke it). Tampered owned source history: custody refusal, exact byte/logical no mutation. Native Telos-owned commitments are deliberately outside scope (tower_ipseity.py:212–263), not silently treated as generic commitments. The remaining retrieval gap is original history.py spreading_activation and cognition.py:661–698; not needed for the no-query policy audit because cognition.py:717–730 filters out all history pressure when no decision text is supplied. This is a qualified no-query scoring/direct-retrieval slice, not a qualified full _ranked_memory_sets port.

Inherited RT-N06 (49 checks, four matched pairs), RT-N07, RT-N08 (80 checks including concurrent quiet-waking controls, three matched acquisitions), custody, lexical and Expression tests passed on both compilers in this run. RT-N06/08 neural max absolute error remained 1.1920928955078125e-7; it is not a new bridge neural-error measure. Measurements use /usr/bin/time in cold native subprocesses, not Python runtime RSS. Combined executable includes existing runtime and concurrent quiet-waking work, not isolated bridge footprint. No formal milestone gate change.

Reproduce after the existing RT-N06 founder generation:
```sh
python test_rt_n09_bridge.py --root "$RUNNER_TEMP/original" --exe build/minimus-lifecycle --rt06 build/rt-n06-results --out build/rt-n09-bridge-results
```

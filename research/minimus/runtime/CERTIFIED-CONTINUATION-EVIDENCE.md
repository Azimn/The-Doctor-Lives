# AS-004 certified retrieval and quiet continuation evidence

Date: 2026-12-02/03 UTC. No formal milestone promotion. Certified reference: `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`. Research branch starting head: `aa615a0b4a8205f853921d6dd5cc06926505b0a9`. Certified main and original P99 were not changed.

## Prior evidence reconciled

Concurrent work `746794f0` and `aa615a0b` supplied certified read-only memory ownership and allowed-graph filtering, retaining the negative findings in [RT-N10 ownership evidence](RT-N10-OWNERSHIP-EVIDENCE.md). Its independent component probe matched all 32 scoped no-query/48 comparisons, including six historical snapshot copies. The original queries and limits still had 19 mismatches. Those historical copies were not run through a complete native cartridge lifecycle. Do not treat the new synthetic query comparisons as a rerun of the independent historical audit.

## Contextual retrieval

`e2d9de8550dc4f156b02bf57e9835f4262416c0e` implements the certified token overlap and matching-only associative seeds in the existing retrieval path. Exact UTF-8 input lengths preserve NUL characters. Query inputs are bounded to 1 MiB and result limits are signed 64-bit, with negative limits producing zero results. Query score is applied before dream accessibility. Ownership, conflict suppression, signed graph propagation and ranking order remain in the same store and implementation. `ba0b2e5ad79c51ac128c5a9d5e02092a9b7da45c` streams complete read-only report rows to an anonymous disk spool, checks freshness before emission, then streams the spool in 8 KiB chunks. This removes the full result JSON buffer, not the underlying retrieval costs. SQLite temporary page-cache budgets are not hard process-memory ceilings. Relevant primary documentation: https://sqlite.org/pragma.html#pragma_temp_store and https://sqlite.org/tempfiles.html. No external code or runtime dependency adopted.

[First matrix](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47036593878) and [spool/benchmark matrix](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47036816997) completed successfully on GCC and Clang. Latter jobs: 144014985511 (GCC), 144014984940 (Clang). Actual pinned Python retrieval oracle, eight previous no-query comparisons and twenty new contextual comparisons per compiler: all 28 matched; maximum observed score error 0.0. Tests include ownership and dream transit, Unicode and NUL, whole tags, no matches, stop words, zero and negative limits, 1,300 requested results, cold malformed history and invalid UTF-8 refusal. Existing sensory and deliberation regressions (216 checks per compiler) remain passing. Scope is read-only, not endogenous selected recollection or certified policy execution. Unexercised input domains and the original 27-fixture full contextual audit remain open.

### Paired retrieval measurements

Same frozen 1300-record archive, compiler and host, maximum of three observed repetitions per arm:

| Measurement | GCC | Clang |
|---|---:|---:|
| Previous no-query peak RSS (KiB) | 4892 | 4680 |
| New no-query peak RSS (KiB) | 5024 | 4756 |
| New full contextual peak RSS (KiB) | 5216 | 5008 |
| New full contextual wall seconds, reported resolution | 0.01 | 0.00 |
| Executable bytes | 375168 | 351776 |

No-query output 3718 bytes, identical SHA256 across versions and repeats: `9d76ab5bcb4b39c5ba6bad24f64fc86248a7f42606dfd645a4c6855629163df0`. Full contextual result 93813 bytes, both compilers: `a657017efc09365d92ac2828468e6607ee51811fb3ec96aa85a7a0f77cd02e1a`. Clang time is below measurement resolution, not zero latency. Slight no-query peak overhead observed; no speedup or RSS reduction claimed. Separately measured legacy mixed runtime peaks 13168/12936 KiB (GCC/Clang); not a complete-engine footprint.

## Certified owned quiet waking

`878c1868196fdc692f3b67880f8828e526ecbf38` reuses the native waking kernel, clock, recurrent image and transaction/custody machinery. Validates certified bootstrap markers, history, latest owned needs/relationships/concerns fingerprints and source custody before attachment. Updates actual and felt needs, then admits the exact certified state_line (Corpus fatigue and existing Affectus-related needs) in the same transaction. No recurrent step is fabricated on quiet ticks. A due commitment or open concern requiring thought still refuses; legacy certified mutation guards remain. Source and pack digests are pinned independently by the caller. The custody check is not a signature or independent proof that an arbitrary source database corresponds to a particular neural NPZ; no historical migration or full memory binding validation by the quiet path is asserted.

[Observed matrix](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47037413439) completed successfully for GCC (144016979597) and Clang (144016979928). Actual certified PretoriusBrain founder initialized protected state, admitted 15 original preawakening memories, and completed two original quiet ticks. Four successive cold native ticks compared to the original reference using native-generated admission UUIDs only as the shared noncognitive identifier. All original database tables/history matched exactly. Recurrent envelope bytes unchanged as expected. 34 named checks per compiler, including exact retries, pre/post-commit fault recovery, tampered protected needs/relationships/concerns refusal, wrong source digest no publication, source unchanged, legacy heartbeat/think/live-run refusal. The oracle founder is original code, not a historical developed individual, and had no new acquisition learning in this fixture. No full Affectus dynamics, autonomous expression, action, dream or deliberate recollection is claimed.

| Measurement | GCC | Clang |
|---|---:|---:|
| Quiet continuation peak RSS (KiB) | 12320 | 12232 |
| Wall seconds, range | 0.03-0.05 | 0.03-0.04 |
| Executable bytes | 387760 | 360256 |

These are scoped native-process measurements, excluding external world, renderer and full deployment costs.

## Reproduction

Run the existing RT-N03 workflow on the recorded commits. Build native and fault executables using its pinned compiler flags and embedded PCRE2 source, check out the pinned certified original, run `test_rt_n10_certified.py` and `test_certified_waking.py` as specified in the workflow. The previous no-query baseline is built from the exact pre-contextual research source. The workflow preserves machine-readable results, raw job logs and inherited regression execution. Use the runtime README for scoped CLI usage. No failed historical audit is erased; no new numerical tolerance is introduced.

## Remaining integration

Certified source-bound acquisition writers and subsequent deliberate/owned policy transaction, then scheduler integration, endogenous selected recollection and verified intention/motor completion remain critical. Extend coverage using genuine learned certified founders and the original historical NPZ/database pairs, not replacements for historical evidence. Full emotional appraisal, Conclave interpretation and Phantasmagorium sleep/dream integration still require actual causal native lifecycle evidence. Preserve M0-M5 gates, P99 build failure evidence and owner release approval.

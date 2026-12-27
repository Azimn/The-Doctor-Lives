# AS-004 reference reconciliation and implementation priorities (2026-12-02)

## Findings that block promotion

Certified main 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0 remains unchanged. Research base ad5aba85e1f9510a339a3725a30d241518ea95c3. The RT-N10 through RT-N14 workflow exercised reviewer-kit oracle bc8f1e085a8604e4c65a24c96090aa4cd2513f62. Its scoped results remain genuine but do not establish certified ownership equivalence. Source inspection at the research base and certified main yielded matching current Python blobs, distinct from the older oracle:

| Source | Reviewer kit | Certified main and research Python |
|---|---|---|
| cognition.py | 8059d42b1e4baa2a5e472c01d976095658664d8a | 5d905717a71ec3b403461e8ed667f7b05301e772 |
| tower_ipseity.py | ccc6f4a00578034fe301dc1b09accad8896b795d | e062da66c0970d4a10230fd07ce306d8bac8e2d0 |
| history.py | 01b245f09868553be0f16f7ad7592370aa2b7bee | 859f7b6d64511e9acf870bac21a5745e3bcf3b95 |
| first_person_governance.py | ff670a5be57ca80cb4ffa6d646f843a1ba9d89a9 | 9a744cbc78d64585f1cb1344787cefd442a1cfe2 |
| dream_retention.py | dffef284f2227bd2670a3a9b7878acff49e44842 | dffef284f2227bd2670a3a9b7878acff49e44842 |

Independent component audit of 581af87 (against certified-equivalent oracle 73b46789) in [RT-N10 evidence](../runtime/RT-N10-EVIDENCE.md) found 4 exact retrieval matches, 16 disagreements, 6 refused copies, plus one failed mutation-injection control. Within no-query/48 scope 16 of 20 returned cases matched, 4 did not, and 6 refused. This was a probe, not an end-to-end sealed cartridge audit. RT-N13 addressed Tower-origin reacquisition on fixtures, not those six genuine developed checkpoint copies. Do not erase or reinterpret the negative results.

Certified _ranked_memory_sets calls owned_memory_ids, filters active rows by typed ownership and canon suppression, and passes the permitted set to signed spreading activation. That set includes some inaccessible owned nodes as transit nodes, not just the direct scored rows. Ownership requires eligible admission phase, exact source/event/content binding, legacy or form-version-2 grammar, typed memory fingerprint and declared plane, and protected preawakening import metadata and manifest fingerprint where applicable. Simply setting an owned plane, trusting a reference in a thought or filtering by first-person pronouns is insufficient. Certified retrieval audit additionally records memory planes. Certified history supports form_version=2 with optional memory_binding; current native structural envelope is the legacy eight-key format. A compatible reader alone is not a complete port. Preserve the actual certified source, not a second authority.

Disposition: RT-N13 and RT-N14 remain in common research runtime with their original scoped evidence. No production main merge; the charter prohibits one absent explicit release authorization, and present implementation does not meet fidelity/independence gates. No new stage numbering and no milestone promotion.

## Implemented repairs and observed results

3d8674fec0c4dd7535f96200278dc151f998a9bb: compute age from integer differences before conversion to floating point, share original-equivalent dream accessibility in both scoring and activated bonus, export actual ordered direct/activated score pairs from the existing temporary relations. The exact same existing oracle calls compare scores at 2e-15 absolute tolerance, including new 2^60 tick fixture with recent ordinary memories and a rehearsed dream. No new memory store, selector, or changed threshold. [GCC/Clang run 47024673589](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47024673589) passed, 107 deliberation checks per compiler; [brain-tests](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47024673448) passed. This fixes the age mechanism, not every discrepancy of the earlier independent certified audit.

d1f81185f058ddd53db4972acfa379480ab14503: refuse unsupported certified ownership declarations before legacy initialization/open and publication; does not implement their semantics. Refusal controls for both plane and canonical-import markers preserve source bytes and leave no destination. For policy-bridge, think-tick and live-run use explicit file-backed SQLite temporary relations with suggested 2048 KiB main / 1024 KiB temp page-cache budgets, fail closed on forced-memory-only SQLite build. P99 donor AETHER (blob 7bcf0f3ffe2a92f983f41ffb97e68e697db155d5) uses fixed scratch and disk-backed bounded query results; adopt that resource principle rather than approximate SimHash retrieval or a second memory store. See https://www.sqlite.org/tempfiles.html and https://www.sqlite.org/pragma.html for spill and cache semantics. Cache limits are hints, not hard process caps. No claim of performance improvement without paired prior-build benchmark. A new 1300-record signed graph fixture compares exact ordered top-48 scores against the actual older reference, checks deterministic replay and whole-state immutability. [GCC/Clang run 47025101760](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47025101760) passed; [brain-tests](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47025101740) passed.

| Observed on d1f81185 | GCC job 143975950515 | Clang job 143975950210 |
|---|---:|---:|
| Native executable bytes | 349488 | 322096 |
| Deliberation suite checks | 112 | 112 |
| Sensory and continuity suite checks | 104 | 104 |
| 1300-record preview peak RSS KiB | 9316 | 8944 |
| 1300-record preview wall seconds | .03 | .04 |
| Highest measured mixed-life process RSS KiB | 13044 | 12912 |

Reproduction: existing workflow .github/workflows/minimus-rt-n03.yml, runtime/test_rt_n09_bridge.py after RT-N06 founder, runtime/test_rt_n08.py integrated trajectory. Compiler logs and uploaded reports retain exact results. No full deployment size or long-duration resource claim; Linux x86_64 only. Observed mixed path remains below 16 MiB stretch target, not a worst-case bound. No 32-bit or Pentium III execution claim.

## M0 actual donor benchmark

bafd7e05f1a1a2aab9ec6701ad7677ffb924f5b7 added isolated CI using actual public donor checkout b4bc05fe32f9ae5b1fa23f106723d6eb6f55cde9 and existing baseline runner. [Run 47025272814](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47025272814), job 143976500768: checkout and pin verification completed; original make micro_replay_run failed at build/persona_host_micro, linker undefined v6_packet_mode_is_situation and v6_interpret_user_turn. Both symbols are in render/prompt_compiler.c (blob 3be4c479f81b7c9e879a2d7ecd2f1a7aa8cec92a); MICRO_RENDER_CORE_SRC contains render/render_backend.c only. No measurements from failed original build. ec7f3cdc5ed69ac03214b617e1c55b1509195c14 schedules separately labelled build-only diagnostic overriding MICRO_RENDER_CORE_SRC to include unchanged original prompt compiler and repeats unmodified arm. [Run 47025499820](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47025499820). Diagnostic cannot retroactively make original baseline pass. No donor changes.

## Restore earlier engineering procedure

Use existing AS-004, M0-M5 and organ-specific protocols; no speculative numbering. Before implementation, reconcile current head, read actual certified function, source pin and existing qualified component. Freeze inputs, tolerance, failure/refusal criteria and resource comparison. Develop only missing lifecycle glue or a faithful port; keep exact single subject, clock, state and action authority. Compare to actual certified oracle and historical developed copies, not a reimplemented Python algorithm. Preserve negative controls and previous results; use both GCC and Clang, cold process, genuine source and consequence, exact or matched stochastic evidence as appropriate. Compare previous native build under same workload before claiming optimization. Commit code, commands, raw results, limitations and register. Parallelize independent components, reconcile expected-head before updates. No arbitrary test-count target and no claim that CI alone is proof of a complete organ.

## Existing component adoption worklist (no new stages)

| Organ | Reuse existing native component | Required certified lifecycle integration |
|---|---|---|
| Synthetic Ipseity | m2/canonical_core.c, ipseity_append.c, state_digest.h, first_person.c | Typed history, exact compact memory/source fingerprint and metadata digest; legacy/new grammar; authenticated preawakening import, source and one-use grants; historical copies and full canonical audit. |
| Sensus | m3/weather_sensus.c, organ_kernels.c, runtime/sensory_lifecycle.h | Preserve neutral ingress; full typed source/percept bindings, object/conflict state and uncertainty; verified certified source path. |
| Corpus | m3/organ_kernels.c, runtime/waking.h | Extend regulation to actual available physical capabilities, fatigue and needs consequences under external world authority. |
| Affectus | m3/weather_sensus.c, AS-002 weather receipts | Native appraisal in same perception/action transaction, persist RNG and driver provenance, compare actual felt effects. |
| Mnemosyne | m3/mn_reconstruct.c, mn_reconsolidation.c, mn_version_guard.c, runtime/deliberation_retrieval.h | Certified ownership/filtering and graph boundary first; contextual retrieval and P4/P5/P6 selected reconstruction, reconsolidation and dream resurfacing. |
| Noesis | min001/minimus.c, runtime/policy_bridge.h, thought_lifecycle.h | Retain full 4096 and verified clock precision; certified query scoring and genuine situated decision with original feasible choice, no duplicate planner. |
| Expression | runtime/speech_delivery.c, speech_self_hearing.c, hearing_lifecycle.h; m3/conclave_expression.c | Original subject-authoring and authenticated actual output/reentry, not just ACK records; optional renderer independence. |
| Telos | m3/mt_native.c, tl_completion.c, persistent PF-T01/TL-N02 and RT-N13 | Port original typed reservation and novel origin, competition and verified consequence; preserve intention through interruptions. |
| Conclave | m3/conclave.c, conclave_expression.c | Native five-spoke interpretation/revision in same source-bound lifecycle, hypotheses not world facts. |
| Phantasmagorium | phantasmagorium/ph_native.c, ph_fancy_native.c; PH-N01/N02 | Integrate actual night cycle, stochastic continuation, dreamed vs lived evidence, learned state and later fragment recall; no forced dream script. |

Priority: first restore certified typed ownership and read/graph provenance, then extend existing unified runtime using qualified Affectus/Conclave, mnemonic reconstruction/Telos completion and Phantasmagorium paths in parallel where interfaces are separable. Port full contextual retrieval only with real certified tests, including the recovered 27-fixture inventory and authentic developed states; no silent truncation to match legacy tests. Whole-engine offline independent life, authenticated actions, expressive delivery, dream continuity and hardware/deployment targets remain open. The complete individual is not qualified. Keep formal M0 inventory, actual donor baseline, historical NPZ lineage and release-review requirements in force.

### P99 build-only diagnostic result (2026-12-02)

[Run 47025499820](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47025499820), source ec7f3cdc5ed69ac03214b617e1c55b1509195c14. Both matrix jobs ended nonzero. Unmodified arm 143977273922 retains the original linker failure. Diagnostic arm 143977273484, using only the explicitly reported Makefile source-list override, compiled the Micro and full-template hosts and built the cartridge. The original donor Micro smoke test printed: `PASSED -- Micro Mode template replay deterministic` (three replies, repeat state JSON, speech ledger and relationship dimensions). Its size report printed text 177794, data 7816, BSS 2193600 bytes, total sections 2379210 bytes; cartridge 479258 bytes, SHA256 f6a5f8768c86a1e4b9bb8a1c43932d2aab5fd48d403fc94d5c912c3d88e1a357. These section sizes are not file size or measured RSS. The independent existing six-process benchmark then failed with `ValueError: micro nondeterministic output` at stage micro; the original smoke test reuses a single cartridge path and wipes its listed sidecars, while the baseline runner starts each process in a separate fresh cartridge directory. Exact divergent fields were not captured by the existing runner. Do not infer the cause or relax equality until a fresh diagnostic records them. No qualifying RSS, latency or full-template runtime benchmark resulted. Preserve both failures; the donor source and Makefile remain unmodified. Actual P99 baseline and M0 remain open. No change to MINIMUS acceptance gates.

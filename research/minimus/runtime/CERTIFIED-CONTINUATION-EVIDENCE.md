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

## Certified experiential acquisition and contextual policy continuation (2026-12-03 UTC)

Starting research head `7f48b07d83a2ee81046afe8acc9fa4de1b28185e`. Certified reference remains `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`.

Implementation `71d9f8e2ae5d6ad6b114cd83bfd4839a1fceec19` connects authenticated neutral visual/auditory ingress to the certified native cartridge. Reuses RT-N08 source registry, HMAC, exact single-use grant, canonical acquisition rows and recurrent step, and AS-004 protected state validation, typed memory fingerprints and atomic append. The certified path has its own HMAC domain. A memory-plane declaration does not suffice: event and memory source, text, kind, evidence class and external flag must match; the exact memory fingerprint binds the admitted history record. Needs update then emits certified state_line with ingress_needs cause before neural learning. Source-bound state, neural checkpoint, request and custody commit together. Source provisioning is trusted offline; no runtime enrollment, external world execution or open-concern thought. Duplicate or stale source packets refuse rather than produce another experience.

[Observed run 47045569121](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47045569121) completed successfully in GCC (144044366997) and Clang (144044367467). Both 92 named checks. Actual certified founder with 15 canonical preawakening memories, two original quiet ticks, four further native quiet ticks, eight successive authenticated native experiences and eight matched original acquisitions on the same evolving individual. Native IDs and engineering timestamps shared with the oracle solely as nondeterministic identifiers/time metadata; cognitive state not normalized. Original database rows and protected history matched exactly at every acquisition, typed memory ownership matched, and acquired IDs were available in certified contextual retrieval; ordered direct and activated result IDs matched. Full recurrent arrays compared using frozen tolerances; maximum absolute error 2.384185791015625e-7 per compiler. Learned recurrent weights demonstrably changed crossing neural tick 8. Forged credentials and duplicate packets refused without mutation; four sensory fault locations and existing three quiet fault locations exercised, with single acquisition after retry and exact quiet recovery. Historical neural lineage and real physical sensory provider qualification remain open.

Implementation `6ae467b7cab8e077541af0abe110afadc92957e6` also computes the original neutral-ingress contextual policy projection within the same acquisition transaction, after the native recurrent step and before persistence. Uses original 14-result certified contextual retrieval, at most eight relevant classified nonexternal direct results, shared action score normalization and needs arithmetic, latest admitted conscious relationship/needs rows and previously admitted Telos origin lookup. No second selector, no use of spreading bonuses as policy history pressure. Returns original-shaped action tendencies and state pressure, including actual provenance; no thought, action, rehearsal, retrieval audit or additional policy decision row. The native result refuses open concerns in this path; it is not general deliberate cognition. Commitments are implemented within the existing ownership scope but not positively activated in the exercised trajectory, and concerns are excluded by the original neutral gate.

[Observed run 47046072751](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47046072751) completed successfully for both GCC (144046040716) and Clang (144046041027). Original [brain-tests run 47046072890](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47046072890) also succeeded. Extended certified trajectory uses relationship and experiment cues, still four quiet ticks and eight acquisitions. 103 named checks per compiler. Full original-shaped neutral acquisition policy audit comparison: exact strings, lists, source IDs, config and revision; numerical values compared within existing tolerances; maximum observed numerical policy error 1.1311571068706172e-8. Maximum absolute neural array error 3.5762786865234375e-7. Actual nonzero needs, relationship and autobiographical history pressure verified. New post-projection fault location tested in addition to prior acquisition faults. Existing lexical, custody, sensory, waking and deliberation regression matrices remain passing. Different text stimuli across the two commits mean resource results below are descriptive scoped measurements, not a controlled before/after overhead experiment.

| Measurement | GCC | Clang |
|---|---:|---:|
| Acquisition-only peak RSS (KiB), 71d9f8e2 | 12844 | 12708 |
| Acquisition and contextual policy peak RSS (KiB), 6ae467b7 | 13276 | 13240 |
| Quiet waking peak RSS (KiB), 6ae467b7 | 12416 | 12208 |
| Acquisition and contextual policy wall seconds, range | 0.09-0.12 | 0.08-0.30 |
| Executable bytes, 6ae467b7 | 396176 | 372824 |

Reproduce using the existing RT-N03 workflow and pinned original archive, `test_certified_waking.py`, native and fault executables, and artifact `certified-waking-results/report.json`. These are scoped native-process measurements, not complete deployment or all-organ qualification. Source stimulus adapters are controlled fixtures, not physical hardware. No P99 donor change, production merge or formal milestone promotion.

Next: generalize this same certified policy projection to deliberative triggers, with original owned context admission, 48-result retrieval, exact candidate ranking, thought generation and rehearsal, source-bound retrieval audit and durable completion/failure semantics. Integrate with native waking scheduler and authenticated acquisition when the original requires thought, before situated motor action or autonomous recollection qualification. Preserve the legacy guards until the respective certified paths pass. Full emotional appraisal, social development, Conclave, imagination and sleep/dream remain outstanding. No historical checkpoint replacement.

## Certified waking thought candidate: raw digest discrepancy (2026-12-03 UTC)

Candidate `6ea645f9ee001697ba207ea745ec2080ea5fece6` shares the existing certified policy arithmetic and native waking thought writer. It advances a due/open-concern waking tick through owned state update, certified 48-result retrieval, selection, rehearsal, history, checkpoint receipt and custody. It does not admit caller-provided contextual thought or grant motor authority. First [qualification run 47046950980](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47046950980), GCC job 144048970134, failed the second thought's raw cross-runtime retrieval state digest equality assertion. Prior comparisons in that arm (including both thought policy values, selected thought text, history and retrieval audit paths/configuration through the second thought) had succeeded. This is a real failed gate, not a full qualification result.

The pinned Python `BrainStore.digest` hashes literal SQL text, including JSON formatting and its policy decision's NPZ checkpoint hash; the native thought writer stores compact native JSON and a MINP checkpoint hash, plus policy values compared at the established recurrent numerical tolerance. Raw cross-runtime equality after a persisted thought is a stronger condition than the prior RT-N11 semantic comparison. Preserve the original failing run and explicitly measure the raw cross-digest result. The follow-up procedure compares each runtime's before/after retrieval digest, every original table and each logical field of the thought, policy and audit records; it checks both representation-specific checkpoint bindings independently, shares nondeterministic IDs and timestamps, and reports rather than erases any cross-format raw digest difference. The exact cross-format digest gate remains open; a scoped semantic match is not its replacement. Added interruption and refusal controls on the actual learned native state. Follow-up qualification pending at commit.

### Observed follow-up

[Run 47046950980](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47046950980) failed the same exact second-thought cross-digest assertion on both GCC and Clang. Follow-up implementation/test revision `4c8f0a560b721464f2b91452a149245ed6e6a798`: [run 47047253968](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47047253968) completed the certified continuation step successfully on both compilers. Four quiet ticks, eight learned acquisitions and two no-query waking thoughts on one native cartridge, compared with the actual certified founder, including four thought interruption controls. The generic overdue commitment is a reference-compatible trigger, not proof of endogenous Telos formation. Exact raw cross-format state-digest equivalence after a thought remains failed, not waived. Qualification is scoped to the observed no-query due-trigger trajectory; open-concern and contextual thought, broad historical migration and whole scheduler integration still require qualification. Latest job observations at documentation commit:

```json
[
  {
    "id": 144049994845,
    "name": "integration (gcc)",
    "status": "in_progress",
    "conclusion": null,
    "scoped_step": "success"
  },
  {
    "id": 144049995124,
    "name": "integration (clang)",
    "status": "completed",
    "conclusion": "success",
    "scoped_step": "success",
    "report": {
      "checks": 139,
      "thought_resources": [
        {
          "rss_kib": 12924,
          "wall_seconds": 0.12
        },
        {
          "rss_kib": 13012,
          "wall_seconds": 0.13
        }
      ],
      "cross_digest_matches": [
        true,
        false
      ],
      "representation_differences": [
        {
          "tick": 15,
          "tables": [
            "policy_decisions",
            "retrieval_audits",
            "thoughts"
          ],
          "native_digest": "28b76e37870c7903c317ed918a8b9bcfaf55cb649648743dd1d35f37a48f5eed",
          "reference_digest": "28b76e37870c7903c317ed918a8b9bcfaf55cb649648743dd1d35f37a48f5eed"
        },
        {
          "tick": 16,
          "tables": [
            "policy_decisions",
            "retrieval_audits",
            "thoughts"
          ],
          "native_digest": "fa4d8b14e11cc1ab294355a947975c4754bb48f4bad0696d6d7f23143d53e2c7",
          "reference_digest": "ce486c98f209464b0ea05e6353b1b069dfb3fd3ec02b1bc5aac4b32df084d1a4"
        }
      ],
      "policy_max_error": 1.1311571068706172e-8,
      "executable_bytes": 377000
    }
  }
]
```

## Certified continuous-life integration (2026-12-03 UTC)

Scheduler commit `f5273f11df6db4950fb60084cf83a567ab154dac` qualifies the autonomous quiet/deliberative waking branch in the existing native executable: the original due threshold is crossed after learned acquisition, with two quiet and two thought transitions, exact retry and fault recovery after the committed quiet prefix. [Full matrix 47057934721](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47057934721) and [brain-tests 47057934656](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47057934656) passed. Both jobs of earlier 47047253968 also completed successfully.

Unconscious sleep replay commit `9fb92f476f77bad1e723fc0389098525c6557f6e` ports original PretoriusBrain.sleep retrieval, cyclic three-memory replay from current ranked ten, full joined encoder input, Unicode-bounded summary, rehearsal and recurrent learning. First GCC build failed misleading-indentation under Werror in cleanup (47058337022); fix `272c9deadca71631279fa675716ec4ad949e40a9` passed [full matrix 47058459669](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47058459669) and [brain-tests 47058459646](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47058459646), 183 continuation checks/compiler. Replays eight times through recurrent tick 16 without waking-clock advancement or dreamed experience. Entire batch atomically commits (stronger than original individual pending replay writes); empty archive refuses rather than original zero-replay response. Explicit host invocation, not autonomous sleep selection. Fault injection: pending, recurrent, rehearsal, before and after commit. Passive dream rehearsal remains excluded.

Appraisal commit `e2b62157c3ef444e942592f8eae9327c4cf827c7`: signed source-authenticated 12-scalar Experience acquisition, original salience and six need deltas, recurrent learning and shared policy projection. Four non-neutral stimuli interleaved with four neutral. Scope excludes actors, high cognitive pressure >=1 and concern pressure >=.65, failing closed rather than omitting required event thought. Full matrix [47058803607](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47058803607) passed, 191 continuation checks/compiler. This is original Experience appraisal, not complete donor weather or social development.

Conclave commit `e5d2109868b49aa25af0ccf14943e14818c8b004`: links the unchanged native five-spoke implementation, invokes the original interpretation algorithms against an active, authenticated, owned observation, persists original schema readings, derives the original compile_readings-style query, admits Noesis thought context and runs shared certified 48-result contextual retrieval/policy/selection/owned thought/rehearsal. One reflection per source, exact retry, four fault controls, no fabricated facts or physical authority, no additional waking/neural tick. Actual original Conclave.interpret, compile_readings and Noesis contextual thought compared on the same learned and slept founder. This explicit authorized observation reflection is not ordinary Tower autonomous interpretation activation or completed reading. Full [47059689310](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47059689310) GCC job 144091780955 and Clang job 144091781277 completed successfully; [brain-tests 47059689555](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47059689555) success.

| Final scoped measurement (208 named checks/compiler) | GCC | Clang |
|---|---:|---:|
| Executable bytes | 430584 | 419232 |
| Acquisition peak RSS KiB | 13172 | 13176 |
| Thought peak RSS KiB | 12992 | 13032 |
| Mixed waking scheduler peak RSS KiB | 13032 | 13092 |
| Mixed waking scheduler wall seconds | .28 | .24 |
| Eight sleep replay peak RSS KiB | 13056 | 13100 |
| Eight sleep replay wall seconds | .23 | .18 |
| Reflection peak RSS KiB | 13056 | 13120 |
| Reflection wall seconds | .12 | .10 |
| Maximum observed sleep array error | 3.5762786865234375e-7 | 3.5762786865234375e-7 |
| Maximum observed policy error | 1.0069983263916171e-8 | 1.0069983263916171e-8 |

Raw cross-digest matches remain [true,false]. The preserved raw mismatch is not waived by logical comparisons. All measurements are scoped native processes in CI, not whole deployment, long-run or Pentium III evidence. Original-founder differential is not historical developed NPZ lineage. Reproduce via RT-N03, test_certified_waking.py and certified-waking-results/report.json. No formal gate promotion or main merge. See [continuous-life worklist](../AS-004-CONTINUOUS-LIFE-PLAN.md) for the remaining verified provider, situated selection, actual intention formation, full weather and experienced dream integration.

## Experimental autonomous idle thought opportunity (2026-12-07 UTC)

Previous exact integration e4ab01f0d5ff0ab3e4f72e8ad7a572f9860b10dd passed brain-tests 47919598701, RT-N03 47919598730 and authentic Tower acquisition 47919598787. Parent bd00caf71bb6c7594bcf27cc14ea1b09cca63840 also contains concurrent owned-concern resonance and relationship-conditioned arousal work; its CI was still in progress when inspected. This candidate uses the existing certified waking transaction and thought writer for spontaneous private thought on quiet laboratory ticks when PRETORIUS_EXPERIMENTAL_SPONTANEOUS=1. Original due/concern triggers retain precedence. The current felt curiosity adjusts a provisional interval of four to six canonical waking ticks since the last actual thought. It is an illustrative bounded game mechanic, not a calibrated psychological model. The new thought is labeled spontaneous and persisted with ordinary canonical retrieval, provenance and recovery. No extra clock, speech, motor intention, new sensory event or neural update. The default path and Tower scope remain unchanged; physical receipt-backed cadence, experimental-mode configuration custody, behavioral calibration and all-organ causal qualification remain open. A sealed founder matched baseline, exact replay, transaction fault and restoration controls are included in the existing GCC/Clang suite. Exact candidate CI pending. No production merge or gate promotion.

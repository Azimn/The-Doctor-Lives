# Project MINIMUS

Status: active research with scoped native qualifications; not a qualified complete ten-organ implementation. See [milestone status](MILESTONE-STATUS.md) and [integration register](release/INTEGRATION-REGISTER.md).
Established: 2026-11-30.

## Mission

Combine the complete ten-organ cognitive architecture of The Doctor Lives with the compact, ownable, renderer-independent C99 runtime philosophy of PersonaConsole (P99). Optimize implementation costs, not the functional anatomy or the continuity of the individual. Pretorius is the flagship test individual; the engine must remain character-agnostic.

MINIMUS is separate from Project ANIMUS. No production release, original ANIMUS branch, or P99 donor branch is changed by this work. The certified V1.0 reference remains authoritative.

## Pinned references

- The Doctor Lives certified main: 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0; verified tree 525712addeeee9b9e4735bb9538d67841173f760.
- The Doctor Lives unified candidate PR #124: e4b8db326fd45043951514f03c5b791c0f914e51; separate research donor, not silently substituted for certified main. Inventory and qualify any selected differences before adoption.
- P99 C99 donor: Azimn/Pretorius, personaconsole-v0.7-checkpoint, b4bc05fe32f9ae5b1fa23f106723d6eb6f55cde9, PersonaConsole_v6 (including V7.2 vitality). Keep donor unchanged.
- Governing anatomy: docs/architecture/ORGAN_REGISTRY.md at certified main. P99 references: PersonaConsole_v6/docs/V6_DOCTRINE.md, MICRO_MODE_V6.md, ENGINE_FIRST_V6_BOUNDARY.md, RELEASE_READINESS.md, HOMUNCULUS_VITALITY.md.

## Non-negotiable functional anatomy

| Organ | Retained responsibility | Candidate implementation/donor |
| --- | --- | --- |
| Synthetic Ipseity | One persistent subject; source-bound, ordered first-person natural-language admission; causal availability to cognition | Port Tower admission, one-use authorization, source checks, replay protection; P99 canonical clock and ledger |
| Sensus | Source-bound perception and uncertain scene binding | Typed input adapters and bounded attentional processing |
| Corpus | Felt bodily state, situated capabilities, verified physical consequences | Compact physiology and external world/body adapter |
| Affectus | Felt appraisal, motivation and development | Existing appraisal plus P99 affect, dissonance and relational dynamics where qualified |
| Mnemosyne | Autobiographical acquisition, retrieval, learning, source attribution and consolidation | Bounded disk-backed archive and associative index; investigate AETHER/LSH |
| Noesis | Recurrent cognition, deliberation and choice | Preserve 4096-unit sparse network initially, existing action selector and learning; qualify P99 procedural biases |
| Expression | Subject-owned intent, communication and acknowledged self-perception | P99 vitality, templates and audit as candidate donors |
| Telos | Self-owned intentions, commitments and prospective continuity | Persistent goal state and P99 open loops |
| Conclave | Uncertain interpretations and associations | Shared associative machinery, bounded hypotheses and P99 schema mechanisms |
| Phantasmagorium | Explicitly imagined or dreamed experience and fragment resurfacing | Preserve existing provenance controls; bounded recombination and simulation |

No organ may be dropped to meet a budget. Ten responsibilities do not require ten executables. All conscious organ output passes through one Synthetic Ipseity boundary and is available in first-person natural language to Noesis; typed frames alone do not qualify. Private latent computations may remain nonverbal. Maintain one canonical cognitive state, one action authority, one clock and one subject. External world authority, audit, host scheduling and renderers are not organs.

Renderers are replaceable and never directly author facts or write cognitive state. Actually delivered/acknowledged self-expression may reenter through the authorized experiential path; do not erase self-hearing to obtain deterministic replay. Distinguish recollection, imagination, testimony and source-verified events. Never silently elevate an imagined or generated claim to world fact. Preserve private state and external authorization boundaries.

## Proposed engineering requirements

| Metric | Target |
| --- | --- |
| Runtime | Portable C99, no mandatory Python, Node, cloud, GPU, network or LLM |
| Portability design reference | 32-bit Pentium III-class x86 as a conservative efficiency and interoperability guide; actual legacy execution is optional and not a release gate |
| Core executable | Under 5 MiB preferred |
| Starter distribution | Under 25 MB compressed (P99 historical gate) |
| Host working set | Under 32 MiB preferred, under 96 MB historical gate |
| Neural substrate | Retain full 4096 neurons, sparse topology, learning traces, input/motor weights and checkpoint continuity |
| Storage | Bounded working memory and indexes; expandable disk archive |
| Time | Deterministic canonical clock and event order; measured responsiveness |

These are targets, not benchmarks. Measure both startup and long-run peak working set, archive growth, cold/warm I/O, CPU utilization, tick latency, and distribution sizes in bytes. Report engine-only, host, world and renderer resource use separately; include all required dependencies in deployment accounting. Physical Pentium III-class execution and legacy-specific certification are optional, not prerequisites for any formal milestone or release. Where feasible, test portable C99 with multiple compilers and representative operating systems/architectures, including a 32-bit build when a suitable toolchain is available. Keep platform-specific I/O, persistence and adapters isolated; avoid mandatory architecture-specific instructions, hard-coded paths, native struct layout in persisted formats, or unnecessary runtime dependencies. Report verified platform support and unavailable tests explicitly; do not claim Pentium III compatibility without actual appropriate target evidence. No optimization that alters cognitive semantics without comparative evidence.

Three profiles: Micro (all ten organs, no LLM, compositional first-person language and template expression); Local (optional local renderer/interpretation tools); Extended (optional larger renderer, rich sensors and tools). Same canonical engine and state format across profiles. Profiles may differ in linguistic capability, not required anatomy. The historical P99 Micro Mode disables AETHER; it cannot be adopted unchanged if this removes required Mnemosyne behavior.

## Implementation sequence

M0: Freeze source manifests and inventory all active certified functions, experimental candidates, persistence schemas, source boundaries, tick ordering, and existing tests. Map each function to native owner, donor, acceptance test and optimization risk. Verify the certified and unified-candidate differences. Baseline Python behavior and P99 resource measurements.

M1: Native recurrent substrate in an isolated research directory. Export actual Python network topology, float32 weights, traces, RNG state or matched random streams, encoder inputs, and checkpoints. Port the encoder, recurrent update, learning, motor scores and persistence. First use float32 with explicit operation order; do not quantize, shrink, or silently change algorithms. Use deterministic replay and compare per-tick activations, weights, scores and choices under predeclared tolerances. Run checkpoint continuation and malformed input controls. Establish CPU/RAM/latency benchmarks on current hardware. A legacy-compatible build and actual legacy hardware qualification are optional supplementary evidence; neither blocks M1 or release.

M2: Native experiential core. Port Synthetic Ipseity, canonical clock, source authorization, ordered admission, single-use grants and transaction-safe persistence. Verify no bypass, forged grants, stale grants, duplicate admissions, recovery, and source-truth separation. Demonstrate causal effect on cognition, not just record creation.

M3: Port the remaining functional organ mechanisms against reference fixtures. Integrate P99 psychology one mechanism at a time; do not create duplicate competing selectors, belief ledgers or memory authorities. Preserve long-term archive and source provenance under fixed RAM. Optimize scheduling only after showing it preserves required time-sensitive behavior.

M4: Run ordinary Tower qualification with a native brain and equivalent world/body authority. Use matched checkpoints, feasible actions, evidence, clock and random streams. Test endogenous action, interruption/restart, memory ablation and restoration, ownership impairment, dream provenance, self-expression receipts, relationships, and developmental divergence. Include renderer-free and simple controller controls. Distinguish parity, novel improvement and failure.

M5: Portability and product qualification. Verify deployment limits, no-network operation, crash recovery, long-duration runs, character isolation, migration integrity, multiple cartridges and renderer replacement on declared supported platforms. Demonstrate portable builds and document platform-specific dependencies and adapters. Legacy-target execution is optional. Keep optional LLM costs separate and fully reported. Do not claim release until explicit evidence and owner review.

## Initial implementation ticket: MIN-001

Build the isolated native neural replay harness, following M0 inventory of the certified neural configuration. Deliver a reference export format, C99 implementation and build instructions, fixture-driven comparison harness, checkpoint continuation and resource report. Use Python as a test oracle, not a deployed dependency. Start with certified parameters; label any unified candidate comparison separately. Freeze tolerances and stimuli before comparing results. No writes to production runtime, existing checkpoints or original ANIMUS research. Do not reduce neuron count or change identity mechanisms. Record failures honestly and stop advancement if parity or resource gates fail.

## Research claims and governance

Functional integration and causal experiments can establish operational properties, not prove subjective consciousness. Treat every donor as unqualified until exercised in the combined architecture. Maintain a manifest of pinned references, changes, measurements, limitations and test evidence. No production merge without explicit owner authorization.

Current status: branch and charter only. No native code, benchmarks or qualification results are asserted.

## Owner clarification: portability and legacy hardware (2026-12-01)

The Pentium III-class reference is an engineering constraint for keeping the engine small, efficient and broadly interoperable, not the intended deployment hardware. Do not delay runtime independence or release for unavailable vintage hardware or its toolchain. Preserve all ten organs, the full recurrent substrate, persistence, independence, resource targets, verified supported-platform execution, and explicit release review. No unsupported platform compatibility claim is authorized. This clarification supersedes conflicting legacy-specific gates in historical reports only; their original evidence remains intact.

## Owner clarification: reusable individuals and honest resource accounting (2026-12-02)

Pretorius is the first complete prototype: a complex, flawed, autonomous game character deliberately unlike a helpful AI assistant. The product objective is a reusable ten-organ simulation engine capable eventually of supporting many distinct persistent individuals in one game world. Complete and qualify Pretorius first; do not delay his working lifecycle for speculative generalization. Isolate character-specific data and rules where practical, then qualify their extraction into cartridges using additional individuals after the prototype works. Never flatten individuality into assistant behavior.

The complete native engine has a preferred 16 MiB working-set optimization target and a current 32 MiB peak design target, not yet measured or guaranteed. Account for all mandatory libraries, their mapped/resident pages and private allocation, allocator overhead, neural state, working buffers, database caches, stack and runtime. Measure cold startup, ordinary activity, learning, recall, dream and long-duration peaks. Report engine process RSS/PSS, private memory, shared costs, full distribution and total host/world/renderer costs separately; do not hide dependencies or confuse process RAM with total physical system RAM. Multi-individual qualification must report incremental per-character and shared costs. Preserve cognitive functionality and exact reference behavior while optimizing.

Include the native PCRE2 source directly in the project, with pinned upstream provenance and required license notices. Prefer a minimal statically embedded 8-bit build, no JIT and no redundant Unicode support when parity permits; retain freedom to modify the vendored source, with documented patches, licensing and comparative tests. No separate PCRE2 installation or runtime download in the intended distribution. Explicitly bound matching allocations and measure the complete native executable. Maintain a system-library comparison only as a research control. Any reduced configuration or replacement matcher must pass existing linguistic and behavioral differentials. Return immediately to authenticated native experiential acquisition after this dependency integration; no unrelated optimization detour.

## Owner clarification: functional floor, not implementation ceiling (2026-12-03)

[Functional floor and creative native engineering](FUNCTIONAL-FLOOR.md) records the owner-authorized freedom to improve or redesign mechanisms subject to equivalent or superior function and the existing identity, authority, resource and release constraints. It supersedes any interpretation of earlier exact-reference-behavior wording as a blanket prohibition on evidence-backed behavioral improvements. Certified main remains the immutable minimum comparator; historical findings and formal gates remain intact.

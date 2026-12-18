# CHIP-002 candidate: current-turn focus

CHIP-001 fixed-output replay at 6719715: all 32 turns completed, no failures.
Strict original Gemma had four replacements; the candidate had zero.
The other three arms had zero replacements under both policies.
This is the fresh-state replay, not the original Tower experiment.
Evidence: https://github.com/Azimn/The-Doctor-Lives/actions/runs/50169624160/job/154713870727

The next experiment changes only dialogue request framing as a bundled
intervention, not memory, model size, generation budget, governor or sink.
The existing pinned LocalOllamaRenderer and local loopback transport remain
in use. Candidate: make the already-admitted current visitor message last,
and provide a fixed role/correction instruction via Ollama's system field.
Baseline: original donor prompt. No new answer bank or semantic rule engine.

Four fresh three-turn encounters per arm: a visitor supplies a detail,
corrects it, then asks for it without providing the new value. Same
SmolLM2 checkpoint digest, temperature zero, 64-token budget, separate
persistent states. The renderer receives only the admitted narrative.
All 24 deliveries must have actual receipt/memory correspondence.

Primary screening outcome: at least one additional correct-only turn-three
answer out of four, no increase in stale-token answers, and no receipt
violations. Exact-token scoring is conservative and not a semantic or
naturalness judge. Inspect transcripts for attribution and relevance
before claiming a conversational gain. If the candidate fails, retain it
as a negative experiment and do not promote it. This small pilot cannot
establish a one-percent change in general intelligence.

The bundled framing change differs from the previously tested relaxed
instruction alone; a successful result requires a follow-up ablation of
instruction vs ordering. This is opt-in research only.

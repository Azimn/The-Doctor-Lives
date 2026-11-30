# M0 functional inventory (initial, not closed)
 
Certified source: 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0. P99 donor: b4bc05fe32f9ae5b1fa23f106723d6eb6f55cde9. See sources.json for full blob manifests and candidate-to-certified file changes. Candidate PR #124 head is 12 commits behind certified main; neural.py is not among the changed files. Do not adopt the older candidate as the reference.

## Neural path verified in source
- doctor_lives/neural.py (a6c3125917062c07b923c17e27bc82cbaabbfaa5): ExperienceEncoder, PretoriusRecurrentSubstrate; default legacy v0.4, 4096 neurons, sensory 512 + 12 scalar + 10 action channels = 534; recurrent attempted degree 32, input attempted degree 10 plus 72 teaching connections per action, CSR duplicates coalesced. Seed 1842, NumPy default_rng, 80% expected excitatory, target rate .08, tau 12, dt 1. Sparse recurrent and input matrices, rates, membrane, biases, eligibility, dense 10x4096 motor weights/bias, sign clipping, homeostatic bias, softmax. No noise or tagging in default. Oja/convergence optional only (B08 disposition).
- cognition.py: constructor loads existing checkpoint or seeds and saves; event ingress calls step(text, scalars, reward=0, learn=True, confidence); then saves; action_scores feeds the existing state-policy bridge; authenticated outcome calls capture_outcome then reinforce_action then save; sleep replays with learn=True and saves without advancing waking store time. Do not mistake the substrate argmax for the actual situated choice.
- Checkpoint schema 1: v/rate/bias, W CSR, excitatory, eligibility, tags, noise, state gain, homeostasis events, last recurrent gain, motor weights/bias, config JSON, RNG JSON, tick. Win and action populations reconstructed by seeded constructor, not stored in NPZ. Export the actual rebuilt arrays instead of replacing PCG64 with P99 RNG. Native checkpoint must preserve static arrays and RNG metadata and fail closed on unsupported profiles.
- Tests: test_brain, test_brain_integration, test_neural_checkpoint_persistence, test_policy_bridge_v04, test_reinforcement_ownership, test_neural_characterization, test_neural_convergence_v05, test_neural_lesions, test_neural_robustness. B08 disallows production promotion of challenger; capacity unresolved. No inference that 4096 is excessive.

## Initial organ crosswalk
| Native responsibility | Certified source / boundary | P99 candidate (not adopted) | Acceptance / risk |
|---|---|---|---|
| Synthetic Ipseity | tower_ipseity, ingress, first_person_governance, projection, chassis | core/engine_clock, memory/speech_ledger, memory_firewall | test_tower_universal_ingress, test_first_person_governance; one-use grants and subject ownership |
| Sensus | tower_sensus, sensus_pilot, environment_port | core/environment | test_six_organ_sensus_pilot; uncertainty/source leakage |
| Corpus | tower_corpus, tower_regulation, lab_corpus_regulation, world provider | core/environment | test_six_organ_noesis_corpus_pilot; feasibility is external |
| Affectus | tower_affectus, canonical_affectus_weather | memory/affect_dynamics, dissonance, relation_dims | test_six_organ_affectus_weather_causal; felt state and motivation |
| Mnemosyne | store, history, recollection, mnemosyne_reconstruction, source_monitoring, reconsolidation | memory/aether, lsh_memory, recall_plasticity | test_six_organ_memory_cognition_feedback, test_recollection; provenance and retention |
| Noesis | neural, cognition, noesis_situated_choice, noesis_consequences | core/plan, core/intent (later only) | tests listed above; do not add a selector |
| Expression | speech_emission, operator_conversation, tower_ipseity | core/vitality, render/templates, speech_ledger | test_speech_emission, test_expression_corpus; actual receipt |
| Telos | tower_telos, tower_prospective, lab_telos, open_intentions | memory/open_loops | test_six_organ_native_goal_choice; continuity and authority |
| Conclave | conclave, lab_conclave_reflection | schema/schema_state, memory/belief_ledger | test_conclave; hypotheses not facts |
| Phantasmagorium | tower_phantasmagorium, dream_retention, dream_resurfacing | memory/reflection (candidate only) | test_dream_retention_and_resurfacing; imagined provenance |
| External authority and host | evidence_authority, small_tower, chassis, store transactions | core/engine_clock, memory/serialize | test_evidence_integrity, test_small_tower, test_state_migration; no second state authority |

The crosswalk is source-location triage, not a full live-call-graph audit. Registry historical 40-function classification is an input, not proof of activation. M0 remains open: per-function active/experimental classification, detailed persistence/write-site audit, full runtime tick ordering, candidate behavioral diffs, reference Python and P99 measurement runs. P99 historical Micro Mode, 25 MB package and 96 MB host gates are not measurements. P99's RNG is xorshift and its hash differs from BLAKE2b; neither can replace reference numerical inputs. P99 is the native architectural donor, not the neural mathematical oracle. No P99 code or production code changed.

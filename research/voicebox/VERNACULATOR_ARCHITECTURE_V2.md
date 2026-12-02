# Vernaculator V2: shared linguistic competence, individual expression
Architecture decision draft | 2026-12-01 | Owner review required

## Decision

Evolve the existing standalone Vernaculator; replace its contraction-centric
design as the primary realization strategy with a hybrid structured realizer
and optional shared learned realization backend. Do not create another brain,
another character, or another research branch. Retain prior implementations
as reusable modules and experimental controls until evidence justifies removal.
Do not commit to a third-party runtime or model architecture before measurement.

The product takes externally supplied intended meaning and renders natural,
distinctive language in an individual's learned vernacular. It is not a
psychological decision maker, source of beliefs, or general autonomous agent.
A generic model must be trained once across many speakers and subjects;
individuals supply small style profiles rather than separate complete models.

## Source boundaries

MINIMUS charter at research/project-minimus, blob
01b6c4b099e235cb89b6d4fcc34c993513fc6f1b; inspected branch head
b505e598be9a606362b0c71d95d873ad01908a27. The RT-N01 protocol at that head
is a proposed first independent lifecycle increment, not evidence of a fully
qualified native brain or renderer integration. Preserve all ten organs, the
full 4096-unit recurrent substrate, first-person natural-language admission,
canonical clock, provenance, checkpoint custody, and acknowledged Expression.
Expression chooses communication and retains the actual delivery journal.
Vernaculator is external to the ten organs and has no canonical write authority.
It must not change Synthetic Ipseity admission or replace Noesis with a parser.

Read EXTERNAL_RESEARCH.md (blob 19d0bca5169376d9bcf7e31983dbd773ce925396)
and FORMATTER_EXPERIMENT.md (blob 5b5c0fc9a3d7a824817e0f66f46364e9800810c8).
Preserve the P99 donor, Python style compiler, native v0.1, HTML prototype
lessons, tiny specialist negative results, ternary kernel and reference cases.

MINIMUS owner clarification supersedes earlier language implying mandatory
Pentium III qualification. Legacy hardware is an efficiency guide, not a
release gate. Make no unverified compatibility claims.

## Proposed functional architecture

Host -> realization request -> linguistic analysis/structured representation
-> candidate realization -> fidelity checks and style ranking -> host approval
-> existing Expression delivery and acknowledgement.

Vernaculator is a reusable library with a standalone CLI for training and
testing. Python may compile resources and act as test oracle. The MINIMUS
production path is self-contained C99. ANIMUS and unrelated applications
may invoke the same library or equivalent versioned request format.

The host provides original intended utterance, speak/silence, approved
meaning or optional structured clauses, communicative purpose, uncertainty,
attribution and approved conversational context. Host-selected voice ID
and profile revision are explicit. Unsupported or ambiguous free text stays
verbatim, rather than falsely reconstructing its semantic meaning. Optional
linguistic structure is an expression-side projection, never a prerequisite
for the brain's first-person natural-language processing. No requirement
to change the existing brain to a symbolic thought architecture.

Shared linguistic resources implement tokenization, morphology, agreement,
tense, negation, question inversion, clause joining, discourse structure,
contextual lexical alternatives and appropriate rhetorical realization.
Investigate a small compiled English grammar using Grammatical Framework,
with SimpleNLG and jsRealB as development references. Compare against a
compact native grammar and licensed lexical tables. Adopt external code only
after pinning revision, license, redistribution terms, dependency audit,
coverage, footprint and portable build evidence. Do not port Java or Node
into deployed MINIMUS. Do not confuse grammar generation with semantic parsing.

Individual adaptation follows PERSONAGE's controlled style variation and
TinyStyler's separation of content from authorship. Consolidate the 52-byte
VNP1 counts and existing 4 KiB Python style data through a versioned common
profile with explicit migration and unknown-field handling. Preserve measured
preferences for vocabulary, syntax, cadence, rhetoric, idioms, humor, metaphor
domains, register and habitual expression. Use evidence counts, confidence,
topic-balanced samples and host-supplied social register. Start with compact
statistical conditioning; add low-rank or learned latent adaptation only if
matched evaluations justify it. Profile training is explicit, reviewed,
speaker-bound and separable from canonical cognition. New vocabulary is not
new belief. Do not treat generated replies as ground truth.

The deterministic realizer generates bounded grammatical alternatives from
trusted meaning. The learned realizer is a competing or complementary shared
backend trained on meaning-preserving paraphrase reconstruction across diverse
voices. Compare a few small architectures on quality and measured resources,
including 1M, 5M and 15M parameter candidates where feasible. Use a larger
language model as an offline teacher and standalone reference driver. Do not
repeat the historical 30-example single-character fine-tuning regime. Train
with family-disjoint data, preserve source content, compare matched precision,
and measure actual quantized artifacts before adopting ternary inference.
Retain P99 n-gram scoring only as a possible style feature, not proof of
semantic equivalence. A model may propose phrasing and rhetorical form, not
introduce new beliefs, actions, commitments, assertions, or unowned thoughts.

## MINIMUS integration contract

Proposed versioned UTF-8/explicit-width ABI with caller-owned buffers and no
native struct serialization. Begin with existing 4096-byte request/output
budgets; account for encoded expansion, profile resources and maximum lengths.
Do not silently truncate meaning. Support unchanged, formatted, silent,
unsupported and invalid/error outcomes with explicit reason codes. Host
retains original text and decides fallback or deferral. Same request,
profile revision, backend version and seed must permit deterministic native
replay where advertised. No calls for host-selected silence. No hidden I/O,
clock, world, cognitive state, or online training authority.

The host must be able to replace or disable Vernaculator without losing
cognition, persistence or ordinary expression. A failed formatting request
must not advance the brain's clock, repeat an acknowledged utterance, or
fabricate successful communication. Journal prepared text and profile/backend
metadata through the existing host transaction and delivery mechanism.
Do not add a second canonical journal or memory store. Compare same pre-turn
checkpoint and intent across backends; acknowledged different surface text
may legitimately become different self-perceived experience only through
the existing authorized path.

C99 Micro must operate without LLM, Python, Node, GPU, cloud or mandatory
download. Optional Local and Extended backends use the same meaning and
voice contract. Keep default total package under 25 MB compressed and host
working set under 96 MB (preferred under 32 MiB); core executable under
5 MiB preferred. These are combined system targets, not a dedicated
Vernaculator allowance. Initial engineering allocation: <= 2 MiB grammar
and lexicon resources, <= 1 MiB formatter transient workspace, <= 16 KiB
per active style profile. These are provisional planning budgets, subject
to measured integration headroom; do not reduce cognitive functionality to
fit them. Report optional model weights, tokenizer, activation state, peak
memory, cold/warm time and package separately and in total. Portable C99,
scalar fallback, GCC/Clang, representative supported platforms, optional
32-bit builds and legacy tests where available.

## Comparative experiment and adoption gates

Freeze development and independent situation-family holdouts before training.
Use the existing VB-F01 cases only for development. Match source meanings,
voice evidence, register and cognitive frames across original text, v0.1,
grammar-only neutral, grammar plus correct/swapped profile, compact learned
neutral/correct/swapped profile, hybrid, and strong reference formatter.
Assess human judges blind to arm and independent of teacher author. Include
unseen topics, ordinary speech, complex argument, uncertainty, attribution,
negation, quotations, quantities, humor, interruption, conflicting cues,
silence, unsupported language and profile contamination. Compare original
content and delivered output. Report semantic errors, naturalness, style
recognition, novelty, coverage, abstention, latency and resource cost
separately. Do not reward unchanged text as good stylistic realization.
No automatic metric alone establishes semantic equivalence.

Proposed initial gate for a sealed 48-family, two-voice battery:
zero observed critical changes to attribution, negation, commitments,
quantities, speech acts or host silence; >=95% judged preservation of
intended content; >=80% correct voice identification for supported,
non-identical voice cases; >=80% of supported turns actively realized rather
than abstained; and a positive paired naturalness advantage versus v0.1
with uncertainty reported. Score unsupported cases separately, do not exclude
difficult cases after seeing results. These are proposed engineering targets,
not validated scientific thresholds or guarantees. No architecture selected
for release on these numbers alone. Record all nulls and failed cases.
Require strict native tests, sanitizer and corrupt-profile controls,
profile migration/isolation, no-network operation, recovery/replay and
integrated resource measurements before adoption. Require owner review.
If grammar plus profile meets quality and budget, use it as Micro default.
If shared learned or hybrid materially improves quality at acceptable cost,
adopt it for the supported tier, with optional model-free fallback retained.
If no arm meets quality, improve shared language data and representation,
not the brain or a new persona-specific phrasebank. Do not repeatedly train
on the sealed test.

## First implementation increment

Build the shared portable profile projection and a typed clause realizer,
including reversible transformations and unsupported-case abstention.
Run the external grammar feasibility and licensing spike in parallel with
a native reference implementation. Compare against v0.1 and the existing
Python formatter. Freeze the common fixtures and report size and quality.
Then connect the selected candidate through disposable MINIMUS adapter
fixtures and existing Expression journal semantics, only after the actual
host interface is verified. Do not alter independent MINIMUS runtime work
or production branches in this design increment.

Status: draft committed to existing research/animus-augmented branch.
No third-party code, trained model, grammar feasibility benchmark, native
integration, CI result, or product qualification is claimed by this decision.

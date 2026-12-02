# Vernaculator: external research and convergence decision
Date: 2026-12-01. Source review, not implementation or qualification.
Continue one standalone linguistic program. Preserve the existing brain branches,
the historical P99 donor, the Python style compiler, formatter and native experiments.
No external code has been imported; licenses, exact source revisions and transitive
dependencies must be reviewed before adopting code or distributing data.

## Relevant prior art
- Mairesse & Walker, Computational Linguistics (2011), PERSONAGE:
  https://aclanthology.org/J11-3002/
  Learned control of linguistic style through parameterized utterance generation.
  Provides the strongest conceptual precedent for a lightweight profile with
  lexical choice, aggregation, and pragmatic markers. Domain and speech-act
  coverage are limited; do not treat parameters as a new personality engine.
- SimpleNLG: https://github.com/simplenlg/simplenlg
  Surface realization from explicit grammatical structure, not arbitrary
  natural-language understanding. Java implementation is a reference, not a
  mandatory P99 runtime.
- Grammatical Framework: https://github.com/GrammaticalFramework/gf-core
  https://www.grammaticalframework.org/doc/runtime-api.html
  Compiled abstract/concrete grammar separation and C runtime. Evaluate a
  small English grammar and lexicon offline; actual binary/resource size,
  compatibility and grammar coverage remain unmeasured.
- jsRealB: https://github.com/rali-udem/JSrealB
  English/French realization, inflection tables and English lexicon (README
  reports 33,926 entries). Useful as development oracle or resource candidate;
  no Node dependency in native deployment.
- Apertium: https://github.com/apertium/lttoolbox
  https://github.com/apertium/apertium-eng
  Finite-state morphological analysis and generation. Evaluate portable
  compact tables or existing runtime only after footprint and license review.
- TinyStyler: https://github.com/zacharyhorvitz/TinyStyler
  https://aclanthology.org/2024.findings-emnlp.781/
  One style-conditioned model, paraphrase reconstruction, authorship embeddings.
  Its 800M-parameter system is a research reference, not a P99 candidate.
  Distill the method rather than require its weights or embeddings encoder.
- llama2.c: https://github.com/karpathy/llama2.c
  https://huggingface.co/karpathy/tinyllamas
  Minimal C inference plus training/export reference, e.g. 15M TinyStories
  checkpoint approximately 60MB FP32. This is story continuation, not evidence
  of dialogue realization. Compare actual 8-bit, 4-bit and ternary models
  trained for the same task. Scalar C99 and P99 target execution required.
- llama2.c64: https://github.com/ytmytm/llama2.c64
  260K TinyStories model on a C64 with at least 2MB REU, float32 weights and
  offline file conversion. Not a chat model. Illustrates resource separation
  and reference/native parity, not sufficient linguistic competence.
- BitNet: https://github.com/microsoft/BitNet
  https://github.com/microsoft/BitNet/blob/main/src/README.md
  Low-bit inference precedent; documented x86-64 AVX2 kernels do not satisfy
  Pentium III. Keep the existing portable scalar ternary kernel; quantization
  alone does not demonstrate quality, speed, or system footprint.
- Evaluation: https://aclanthology.org/N19-1049/
  https://aclanthology.org/2022.acl-srw.23/
  Separate style intensity, semantic preservation and naturalness.
  Bidirectional implication is a useful offline audit, not a perfect guarantee.
  Check explicit claims, negation, attribution, modality, quantities, speech
  acts and commitments in addition to similarity; retain independent judges.

## Architecture decision: proposed next experiment, not a new organ
Use the existing host intent/subject frame and the standalone formatter
contract. Adopt a compact typed clause/discourse representation for meaning
supplied by the host; do not assume a deterministic free-text parser can
recover arbitrary meaning. Keep original text and abstain if unsupported.
Use a shared grammar/lexicon with licensed reusable data, not character-coded
phrase banks. Generate a bounded set of meaning-preserving realizations with
grammatical features, optional syntactic alternation and contextually safe
lexical choices. Learn a voice-specific style vector from topic-balanced
approved samples. Retain v0.1 contraction counts and Python profile statistics
through a versioned projection. Reuse old integer n-gram scorer as a style
ranking feature; do not make it an oracle of semantic equivalence.
Keep a shared learned realization backend as a matched experiment, not a
mandatory dependency; train on diverse speakers and paired paraphrase
reconstruction with style conditioning, not a single 30-example character.
Reference driver may be a larger model outside deployment. Host chooses
meaning, silence and action; linguistic engine does not create new beliefs.

## Evaluation and stage gate
First compare identical source meanings across neutral, two correct styles
and swapped profiles. Compare v0.1 unchanged baseline, grammar-based
realizer (with/without style), and strong reference model. Measure coverage
and abstention along with semantic fidelity, fluency, style discrimination,
topic-independent generalization, repetition and latency. Reserve new
situation families for independent blinded assessment. An unchanged baseline
may preserve meaning but fail style; a fluent rewrite may change meaning.
Report both rather than allowing one score to conceal the other.

Native target remains 32-bit Pentium III-class C99, no required GPU, network,
Python, Node, or model download. Preserve complete package <25 MB compressed
and host working set <96 MB, preferred <32 MiB per MINIMUS charter.
Measure all resources including model/grammar files, tokenizer, activations,
brain and full process memory. Test scalar 32-bit builds and actual legacy
hardware or clearly labeled emulation before claiming P99 compatibility.
No external library benchmark or full runtime test was executed in this review.

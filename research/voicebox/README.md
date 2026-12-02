# VoiceBox: shared linguistic adapter

This workbench is not a third cognitive architecture. Parent ANIMUS research commit:
9ff71ba93795548b3f429d62bda8dcf505e3e533. The existing brain, Synthetic Ipseity,
turn journal, speech journal, and canonical state remain authoritative.

## Try the Python adapter

Install the parent runtime and its pinned donor as usual, start local Ollama
and pull a capable model. Use a disposable research state:

    python -m doctor_lives.voicebox --state voicebox-state --model qwen3:8b --say "Perhaps nature has a monopoly on beginnings."
    python -m unittest discover -s tests -p test_voicebox.py -v

Model is explicitly selected; 768 output tokens are available by default,
with adjustable temperature, seed, context and output budget. On interrupted
delivery, resume with the same model and settings. The existing host journal
retains prepared speech and acknowledged emission, not a second memory store.
Do not point the experimental command at production state.

## Portable interface

Input: UTF-8 source-admitted first-person narrative, supplied by the owning
runtime. Output: UTF-8 proposed spoken words. Transport: bounded JSON over
loopback Ollama /api/generate. The model has no direct world, memory, motor,
identity, tool or state authority. The owning runtime retains output validation
and acknowledged self-expression. A C99 host can implement the same transport
or invoke a separate process; no Python object or database is part of the
adapter interface. A native port is not yet implemented.

## Evidence and limitations

This initial implementation enables a more capable model and greater expressive
freedom at the existing renderer seam; it does not demonstrate that upstream
cognition has improved. Existing first-person governor remains enabled and may
replace otherwise natural utterances with its fallback. No silent-turn support
or new cognitive reasoning loop is implemented. Quoted data and a system message
do not guarantee confidentiality, prompt-injection resistance or factual accuracy.
Live model comparisons and blinded human judgments remain required.

Compare identical admitted frames using the old renderer and VoiceBox on the
same model, then compare model capability independently. Record raw and delivered
responses separately, including fallback, novelty, relevance, character voice,
reasoning quality, attribution, privacy and latency. Add a strong character-only
baseline and holdout prompts. Do not equate eloquence with brain-owned thought.

## P99 hardware contract (mandatory)

Pinned P99 V6 references: Azimn/Pretorius at
b4bc05fe32f9ae5b1fa23f106723d6eb6f55cde9, docs/MICRO_MODE_V6.md,
docs/RELEASE_READINESS.md, docs/ENGINE_FIRST_V6_BOUNDARY.md and
render/prompt_compiler.h under PersonaConsole_v6. MINIMUS charter supplies
the Pentium III-class 32-bit x86 target and preferred 32 MiB host working set.

The complete offline default distribution must remain under 25 MB compressed
and the entire host under 96 MB working set, without mandatory Python, Node,
GPU, model download, network, or inference process. Native implementation is
not a separate brain. The optional external model tier must be accounted for
separately and must never be necessary for boot, continuity or ordinary use.
The sub-1B P99 optional model tier is not automatically compatible with the
96 MB offline gate; measure all weights, runtime and inference allocations.

Native prototype: native/voicebox.h and native/voicebox.c provide a character-
agnostic C99 callback ABI with zero heap allocation or I/O. Inputs are
host-validated UTF-8 NUL-terminated strings (disclosure-approved narrative,
cartridge identity, selected purpose, attributed visitor text). Input and
output buffers must be disjoint and backend code must respect capacities.
Combined input text is capped at 4096 bytes; output at 4096 bytes. Recommended
caller packet and output buffers total 28,673 bytes. No memory or action
authority is provided. Backend absence or failure returns explicitly labeled
host-selected fallback, or unavailable; it never fabricates an utterance.
This ABI is not a semantic security guarantee or an independent language model.

Reproduce:
    cd research/voicebox/native
    gcc -std=c99 -Os -pedantic -Wall -Wextra -Werror voicebox.c test_voicebox.c -o vb-test
    ./vb-test
    clang -std=c99 -Os -pedantic -Wall -Wextra -Werror voicebox.c test_voicebox.c -o vb-clang
    ./vb-clang

Verified source blobs 61797482d2d46628f9e94097f242836d2c02c3f0 (header),
471e7621c567a01793ab3cfafe1ae118ed57af0f (implementation),
cf6be80c549ca82f87494de86cc98cc1cea8f3cf (tests). Both strict C99 builds
passed the supplied assertions on modern Linux x86_64. GCC -Os object file
3832 bytes, size reports 1666 text, 0 data, 0 bss. These are adapter-only
measurements, not deployed process memory, inference costs or legacy runtime
qualification. Attempted gcc -m32 -march=pentium3 compile blocked by missing
32-bit libc development headers. Actual target execution remains open.

Next implementation: map existing P99 RenderContext and cartridge vitality
into this interface, then compare native compositional realization using
existing P99 templates, lexical resources and libplasticity against small
language model and strong language model controls. Develop compact grammar,
discourse and lexical realization without a second psychological planner.
Offline fallback alone is not satisfactory expressive quality. No claim
of parity with large-model linguistic competence. Preserve identical brain
state authority across backends. Python's earlier narrative adapter is not
yet wired to the native structured packet; prove parity on matched turn
fixtures before adopting the shared ABI in ANIMUS or MINIMUS. Both existing
branches remain unchanged.

## Shared linguistic faculty and learned individual voice

One reusable base linguistic model is the intended deployment architecture.
Individual voice is conditioning data, not a duplicate model, personality,
memory or decision authority. Future learned low-rank/style adapters must be
evaluated for storage and quality separately from shared weights. Train general
language across diverse speakers and topics; evaluate unseen topics, distinct
voices, and counterbalanced content. A character's vernacular must not substitute
for semantic understanding. Never train on visitor text as if it were the subject.

The initial Python style compiler (doctor_lives/voice_style.py) learns relative
word and adjacent-word frequencies from approved, speaker-bound samples
against an independently approved neutral reference corpus. It also measures
sentence length, contraction and question frequency. The versioned JSON
profile is bounded to 4096 bytes, contains no full training turns, and can
be reviewed and filtered for private or identifying lexical cues before use.
Repeated terms can reflect topic instead of style; use matched-topic samples
and evaluate that confound. Approval metadata is a trusted offline host
assertion, not cryptographic authentication. No online learning or automatic
reinforcement of generated mistakes is enabled.

    python -m doctor_lives.voice_style --voice-id pretorius --samples approved.jsonl --reference-id neutral --reference neutral.jsonl --out pretorius-style.json
    python -m doctor_lives.voicebox --state voicebox-state --model qwen3:8b --voice-profile pretorius-style.json --say "What do you make of the evidence?"

Each JSONL row: {"speaker_id":"pretorius","origin":"authored_dialogue","approved_for_style":true,"text":"A reviewed sample."}
Other approved origins are approved_speaker_sample and reviewed_utterance.
The reference rows use their own separate speaker_id. The generic Python
renderer accepts explicit voice_id, identity and style_profile; the existing
CLI is still Pretorius-specific because it invokes the Pretorius host.
Profile identity must match the host-selected voice ID. The shared model
instruction no longer contains a character name. The native 4096-byte total
turn budget is smaller than the maximum standalone style profile plus
narrative; a compact projection/conditioning ABI remains to be implemented.
Do not merely concatenate full profiles to native packets.

Tests/test_voice_style.py (repository path tests/test_voice_style.py) covers
distinct profiles, corpus order independence, unapproved samples, cross-voice
rejection, and generic renderer packet separation. Tests have been authored
but not executed in this change. Profile cues are not a trained generative
adapter; live linguistic quality, unseen-context generalization and target
hardware qualification remain open. Neither cognitive branch was changed.

## Consolidated lineage and continuation contract

Vernaculator P99 is the native realization track of the shared linguistic
faculty, not a replacement for or abandonment of previous prototypes.
Retain the following distinct research assets and their evidence:

- P99 PersonaConsole V6 donor at Azimn/Pretorius
  b4bc05fe32f9ae5b1fa23f106723d6eb6f55cde9:
  prompt compiler, cartridge vitality, dialogue/voice, integer n-gram
  scoring, mutation banks and Micro Mode. Use these as donors or baselines;
  do not equate template variation with semantic generation.
- Tiny Character Specialist PR Azimn/Artificial-Life-Research-Journal#36:
  preserve the negative training results and original intent schema.
  See TINY_SPECIALIST_CONTINUATION.md and native/ternary.{c,h}.
- VoiceBox Python style compiler doctor_lives/voice_style.py:
  contrastive lexical/phrase statistics and cadence proxies, bounded 4 KiB
  serialized profiles. Generic renderer doctor_lives/voicebox.py is an
  optional experimental reference, not the canonical thinker.
- Independent formatter.py and formatter_dev_cases.json:
  meaning-preserving contract, host-owned silence and fixed reference
  examples; do not confuse fixture replay with model quality.
- Uploaded vernaculator.zip HTML prototype: prior design reference for
  deterministic transformation and fidelity tracing. Its invalid
  substitutions and invented certainty remain negative cases, not features
  to port blindly.
- vernaculator_p99/: native C99 v0.1, 52-byte contraction profile,
  independent corpus-learning and realization CLI. Narrow scope is an
  initial native implementation, not a reduced final specification.

The final shared engine must support grammatical and semantic understanding,
contextual metaphor/humor and conversational structure as linguistic
competence, conditioned by individual vocabulary, syntax, cadence, rhetoric,
idioms, humor, metaphor domains, register and habits. The host supplies
meaning, stance, audience and communicative intent; rendering must not
silently introduce beliefs, certainty or commitments. Preserve a shared
general model/linguistic resource with compact per-person adaptation.
Keep general competence and learned voice separate; no character-specific
core code or mandatory separate model per individual. Training is offline
or explicitly approved; generated dialogue is not automatically treated as
ground truth. P99 deployment constraints remain binding.

Next convergence milestone: establish a versioned common style representation
and native projection of the Python statistics, then learn and exercise
context-aware syntax and lexical/register preferences. Do not merely
concatenate JSON and VNP1 profiles, or discard broader features to fit
the v0.1 structure. Evaluate held-out same-meaning/different-voice cases
with profile swaps, neutral controls and independent semantic/style judges.
Reuse the historical tests, reference formatter and learned arithmetic
work; measure actual total runtime, not only interface footprint.

Regression correction: GitHub job 143104380772 failed the original
test_individual_profiles_and_determinism because the contraction detector
omitted common 's forms, notably that's and let's. Fixed in
fa3c4f378efd903f3c0555028e549c3345272d41 without changing the original
assertions. Exact source blob aadc04d16dbc7e3c111c5b31402f2f5caa937be0 was
locally verified; reproduced original metric 0/0 before fix, 0/307 after.
Seven additional count cases passed, including curly apostrophes and
ordinary noun possessives; permanent regression test added in
a6fe8a909460594fa2665193d2a80e576382e04b. This is a bounded English
heuristic, not a complete morphological analyzer. Regenerate affected
style profiles from approved samples when migrating the prototype.
Full brain CI on corrected head has not yet been verified here.

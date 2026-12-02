# Vernaculator V2 increment 01: common profile and structured realization

This is a native reference implementation of the first increment in
../../VERNACULATOR_ARCHITECTURE_V2.md. It preserves v0.1 and consumes both
the prior Python style compiler and native VNP1 profiles. Neither MINIMUS
nor ANIMUS cognitive code was changed.

## Reproduction

From research/voicebox/vernaculator_p99:

    make all test test-v2
    make clean-v2

The test resource compiler requires Python only offline. Runtime
realizer.c and vernaculator.c are pure C99 with no heap, file, network,
clock, model, or canonical brain-state dependency. A host provides
structured clauses and remains responsible for final approval/delivery.
Keep original text for unsupported or invalid requests; do not substitute
an invented utterance or treat an error as successful speech.

## Implemented

VNP2 is a 1321-byte explicit little-endian format. Header is 28 bytes
(magic, revision, five uint32 statistics), voice ID is 65 bytes, 16 word
cues of 41 bytes and eight phrase cues of 65 bytes, followed by the original
52-byte VNP1 block. The native loader validates size, version, voice ID,
basic statistical bounds, UTF-8 structure, zero padding and nested profile
before publishing a new profile. VNP1 data has no embedded speaker ID; the
offline operator must verify that both input profiles belong to the same
speaker. VNP2 is not a cryptographic authenticity or integrity mechanism.
The Python compiler validates the existing VoiceBox schema and preserves
all its fields; no style-learning data is discarded. If no VNP1 is supplied
native contraction preferences start neutral.

The native realizer supports seven pronoun subjects, 31 explicitly inflected
verbs, simple present/past, eight modals, negation, yes/no question inversion,
and one or two independent clauses linked by and/but. It consumes the
existing per-contraction evidence and learned sentence-length statistic.
All other style cues are retained but not yet used in generation. Host
complements are opaque bounded ASCII phrases, not parsed or rewritten.
Question inversion never triggers contraction substitution. Unsupported
verbs, Unicode or punctuated complements, compound questions and
incompatible tense/modal combinations return unsupported. Explicit silent
turns produce empty output. This is not arbitrary-text semantic parsing,
a general English grammar, or a learned neural generator.

## Actual observed evidence

On modern x86-64 Linux, strict GCC and Clang C99 and GCC address/undefined
sanitizers each passed 23 grouped checks. Original v0.1 tests also pass.
Reproduced the Makefile test-v2 target in the repository-relative layout
using the existing Python compiler source, hash
aadc04d16dbc7e3c111c5b31402f2f5caa937be0. The checked synthetic corpora
are repeated three-example development fixtures, not independent evidence
of speaker recognition, naturalness or generalization.

The same intended contrast yields:
formal: I doubt the result, but we need another measurement.
casual: I doubt the result. But we need another measurement.

The same negative knowledge assertion yields:
formal: I do not know the result.
casual: I don't know the result.

GCC -Os realizer.o reports 3906 bytes text, 904 data, zero BSS; this excludes
the existing v0.1 object, library/runtime/link overhead, caller buffers,
profiles and host. Serialized profile 1321 bytes; measured native struct
1316 bytes on this host. Compiler-reported static stack frames: vn2_load
1408 bytes, vn2_realize 1360 bytes, clause 400 bytes, not whole-program
peak stack. No integrated MINIMUS footprint or target-platform claim.

Verified source blobs:
realizer.h 8711e6c81dfe53733e0f656d563db1f5a09ba691
realizer.c c335cfc9356b742089f1e9c76b111c2e8f427450
profile_compile.py ddee22f1853bd62e404858d66644aed7fd92b7f2
fixture_profiles.py b82a5da062b712d90566efc17f6aa09510a626b1
test_realizer.c ed2718a6f2ac5e8a9b2bfc9c67ebb788b2dfa73c
parent Makefile 3471df3619f48a9973c65b9aeb9094f2ffb69eb8

## Next convergence gate

Evaluate external grammar feasibility against this reference, including
license, compiled resource size, C runtime dependencies, coverage and
build portability. No third-party grammar was adopted or benchmarked
in this increment. Broaden lexical/morphological coverage using licensed
resources, consume learned vocabulary/register/rhetorical cues only
where compatible with meaning, then test on diverse independent corpora
and sealed paired style/meaning fixtures. No full branch CI or legacy
hardware execution was verified here. MINIMUS's actual host interface and
Expression recovery/acknowledgement behavior must be exercised before
integration. Continue the compact learned realization experiment rather
than treating this limited structured grammar as final linguistic quality.

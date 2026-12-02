# Vernaculator P99 v0.1

Independent C99 linguistic formatter, not a cognitive organ or a new character.
The uploaded vernaculator.html was inspected as a design reference; its
unconditional lexical swaps, ambiguous contraction expansion, added certainty
and inserted social acts are deliberately excluded. No donor source is copied.

## Build and use

    make all test
    ./vernaculator learn individual.vnp < approved_speech.txt
    ./vernaculator format individual.vnp < intended_utterance.txt

The learn input consists of separately approved utterances, one per line.
The operator is responsible for source attribution and permission; the native
52-byte profile is not identity authentication. Keep a separate file per voice.
Format processes one entire bounded turn, including newlines, and does not
modify the profile. The caller chooses when to speak and owns the content.
The reusable library has no heap allocation, I/O, model, GPU or network.
It takes caller-owned disjoint buffers, bounded to 4096 text bytes.

## Implemented

Twelve reversible negative-auxiliary contraction pairs, with per-rule
learned preferences, minimum three observations and 75% support. Uncertain
preferences leave the input unchanged. A preceding explicit subject pronoun
is required to avoid expanding inverted questions incorrectly. Quoted,
non-ASCII, or markup-like input is conservatively copied rather than changed.
Uncertain constructions such as I'd and it's, lexical substitutions and new
modalities are not synthesized. Versioned little-endian VNP1 serialization
stores 24 uint16 counters in 52 bytes. No learning from unreviewed output.
This is a limited surface formatter, not a proof of semantic equivalence.
It does not yet learn broader syntax, idioms, rhythm or discourse style.

## Measured modern x86-64 Linux results

Strict C99 GCC and Clang builds passed the same regression assertions.
GCC address/undefined-behavior sanitizer build passed. CLI tests trained two
separate profiles, formatted the same held-out text with each and rejected
oversized and embedded-NUL input. Compiled GCC -Os library object: 5576 bytes
on disk; text 2293 bytes, data 256 bytes, BSS zero (size tool). Profile 52 bytes,
and recommended two text buffers total 8194 bytes. 100000 short renders took
0.039 s GCC and 0.026 s Clang CPU time on this modern host (hot synthetic
microbenchmark, not legacy device throughput). Source blobs exactly match
the locally tested versions:

    vernaculator.h      2c6132fde7a447e08dcd057a449d911ce2af5b4b
    vernaculator.c      1d3ebc3719d33b37135bc5976538ab9f071ed77e
    test_vernaculator.c 60217752e5b45c30b52a3e2fd30c3acafe771ecb
    vn_cli.c           d4bff05cb9ead444bc07dad0471e516582a08ce9
    Makefile           1928f63cbf3f0780cc888ed30a17778a4a96e816

GCC -m32 -march=pentium3 compile attempt was blocked by missing 32-bit libc
headers. Actual P99 hardware performance and total integrated resource
budget remain unverified. The original ANIMUS and MINIMUS branches remain
untouched.

## Next milestone

Build a bounded tokenizer and clause analysis supporting affirmative and
negative auxiliaries, inversion, ambiguity, and quoted speech. Learn
individual lexical/register preferences from matched-topic corpora;
require contextual compatibility and abstain on meaning changes. Compare
identical source meanings and independent reference realizations across
profiles, including expressive depth, semantic fidelity and style novelty.
Do not mistake contraction variation for eloquence. Keep native deployment
free of Python, mandatory models or inference services; use richer models
as reference drivers, not as a required runtime. Preserve the original P99
under-25-MB starter archive and under-96-MB host working-set gates.

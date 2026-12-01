# Tiny specialist continuation: VB-T01
Status: packed integer arithmetic prototype, not a trained language model.

Recovered October 12 experiment: https://github.com/Azimn/Artificial-Life-Research-Journal/pull/36
Pinned head 53a8537bef099569c8c854c57b7502d0bbe8658c; programs/tiny_specialist/run_cpu_smoke.py and teacher_examples.json, character_bible.json, intention_schema.json. The 720-step LoRA fit to 30 cases failed held-out relevance and was FP32. Do not reuse its training set as a quality benchmark or claim a failure of all tiny models. Both previous model runs and legacy C99 observations are preserved there.

P99 donor b4bc05fe32f9ae5b1fa23f106723d6eb6f55cde9:
PersonaConsole_v6/render/templates/ngram_lm.{c,h} implements integer character-level style scoring (up to five-gram backoff), not a semantic decoder. mutator.{c,h} expands cartridge synonym banks. Retain as baseline or optional candidate reranking, not the primary new generator. No donor code changed.

VB-T01 native/ternary.{c,h} packs five weights in one byte (base 3, 0=0, 1=+1, 2=-1), computes exact signed int8 activation dot products into int32, rejects invalid weights, reserved bytes, noncanonical padding, size and accumulator overflow bounds. No heap, network, model or floating-point dependency. This is not quantization-aware training or a trained neural model.

Reproduce in native/:
    gcc -std=c99 -Os -Wall -Wextra -Werror -pedantic ternary.c test_ternary.c -o vb-t01
    ./vb-t01
    clang -std=c99 -Os -Wall -Wextra -Werror -pedantic ternary.c test_ternary.c -o vb-t01-clang
    ./vb-t01-clang

Modern x86-64 Linux observed: GCC and Clang each 10,000 exact randomized scalar-reference comparisons and five negative controls passed. 4096 weights occupy 820 bytes. 100,000 repeated 4096-weight dot products took 0.726 and 0.663 CPU seconds respectively in this run (hot-cache synthetic microbenchmark, not tokens/sec). GCC -Os object 1760 bytes, text 493 bytes, data and bss zero. Tested blobs header 6520928ab6f08e0b7db3a463d0386b867169a11f, source 131212a300ed5b468f1a489f6d134fdb43eee63e, test 83242a4f112dab5e2694cebc30a564bb401ec6ad.

Packing lower bound for 10M / 30M / 100M ternary weights: 2 / 6 / 20 decimal MB, before row padding, scales, embeddings, vocabulary, metadata, state, executable and full host overhead. No actual Pentium III test. No linguistic behavior or model quality inferred.

Next experiment: recover the prior six-field intent schema and source-qualified subject frame. Build a varied training curriculum with situation-family separation, explicit provenance, general linguistic competence, and independently authored sealed evaluations. Compare low-bit learned models with original P99, stronger external model and equivalent-context untrained baseline; do not train on evaluation prompts. Select architecture based on actual deployment footprint and held-out language quality, not parameter count alone. Investigate recurrent/compact context mechanisms to limit activation memory, and verify quantization quality against the corresponding trained reference before native adoption. Keep VoiceBox character-neutral and preserve both brain branches. No release qualification.

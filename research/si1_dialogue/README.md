# SI1 dialogue pilot results, December 29, 2026

Keep the original checkpoint. Both experimental adapters lowered development loss but degraded performance on the new conversations.

| Model | Dev loss (nats per target token) | First turn alone | First turn with recall | Follow-up alone | Follow-up with recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Base | 4.658 | 0/6 | 4/6 | 4/6 | 3/6 |
| Epoch 1 | 3.495 | 0/6 | 2/6 | 1/6 | 1/6 |
| Epoch 2 | 3.422 | 0/6 | 0/6 | 0/6 | 0/6 |

Counts are expected string appearances. The original model with recall answered the switch, key, label and multiplication probes with their target terms. Without recall it missed both arithmetic numerals. With the 7 times 8 fact provided it also produced 63 on the subsequent 7 times 9 question. One pair does not establish arithmetic ability. Eight of twelve original replies without recall reached the token limit, versus one with recall and none for the adapters. Brevity alone was misleading.

Read the *.direct.jsonl and *.dialogue.json transcripts. The separate bash matched.sh check removes the direct-answer formatting from the final adapter on four dialogue scripts. It still repeats the same chair assertion after the visitor explains that one guest is a cat. No reliable improvement in conversation was observed. The training distribution is dominated by short opinions, with no explicit reward for using changing memories. The experiment cannot distinguish the effects of data mix, training strength, model capacity and decoding. Next compare a lower learning rate with a mixed set of corrections, memory changes, abstentions and ordinary exchanges. Reserve fresh scripts for the new evaluation.

For a local demonstration with the private adapter package, install requirements.txt with CPU PyTorch, run python fetch.py then python chat.py epoch1 or python chat.py epoch2. Use python chat.py base for comparison. The demo is model-only. Weights and corpus are excluded from public GitHub. The private ZIP contains both adapters, without the base model or source corpus.

This CPU pilot isolates a narrow question. Does training on Pretorius opinions and rejoinders improve generated answers, including when a native MINIMUS memory component supplies relevant information?

## Provenance and reproduction

Use Python 3.12, GCC, and the versions in requirements.txt (CPU PyTorch). In this directory provide train.jsonl and validation.jsonl from Azimn/datasets at 0e764eba7606ed673e78779ec6eef6022a0ec763 under pretorius/exports. Run bash run.sh. The fetch script checks SHA-256 digests before the local model code runs. Use the pinned model source only. The model is plasmova/Superintelligence-1 at ba4ae3a5e9423f31fd2fe5d1c654ce124374acce. The missing output tensor is tied to the input embedding, checked by object identity. The base arm has zero adapter output. A preliminary training pass selected only standalone examples and was discarded. The corrected run used four CPU threads in training and one for evaluation. The packaged script defaults to one thread throughout, so small numerical differences are possible.

The automated filter in check.py prioritizes follow-ups, removes repeated targets, limits length, screens for selected biography markers, and rotates four question openings. selected.json contains one-based training line numbers. The 619 source rows yielded 256 selected exchanges, including 99 follow-ups. Each example trains only the final assistant reply. The earlier turns are context. No exact normalized answer overlap with the 55 development rows was found. The same filter kept 43 development examples totaling 1064 target tokens. No exact test question matched a selected user prompt. Semantic overlap is possible. The prompts are synthetic. No private histories, film transcripts or legacy archive files were added.

LoRA uses rank 8, scale 2, last eight blocks, Q/V/O and MLP down projections, 294912 trainable parameters. AdamW learning rate 0.001, batch 8, gradient norm limit 1, two epochs, 64 updates. The adapter is a custom safetensors state dictionary loaded by evaluate.py. It requires the base weights and this wrapper. For evaluation alone, supply the validation file and adapter, run python fetch.py and compile recall.c as in run.sh, then run python dialogue.py epoch2.

## Scope

Six two-turn synthetic scenarios use greedy decoding with a 48-token reply limit. Both arms request direct answers and prefill an empty reasoning block. This differs from the bare training prompt. An earlier short generation attempt spent its budget on reasoning and was excluded. This test cannot isolate the impact of that formatting difference. First-turn prompts request five arbitrary facts and one arithmetic result. The next turn changes five facts and asks a new multiplication question in the sixth case. The original memory remains present, deliberately testing stale information. Each model sees its own previous answer. Four additional three-turn conversations probe humor, pragmatic advice, clarification and uncertainty without memory.

The memory arm compiles the real MINIMUS decision and reconstruction kernels and extracts the ASCII overlap functions from runtime/mnemosyne_reconstruction.h at 20411088381c7dfedf09a5b0094cd9529cbd27a3. Fixed high uncertainty and importance favor recall. A six-fact fixture with equal detail strengths supplies candidates. Native ranking selected the intended fact in all six cases. A Python wrapper inserts the result into the system message. This does not exercise acquisition, autonomous scheduling, memory revision, the whole ten-organ host or a separate plain retrieval control. It cannot establish superiority over simple context injection.

A hit means the expected word or numeral occurs anywhere in a reply. It can reward parroting, errors and contradictions. Read the raw replies. These are descriptive counts from a small pilot with one seed, without blinded preference judgments or external character baselines.

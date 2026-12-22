# How much neural computation does a character need to express a thought?

Exploratory MINIMUS study, December 21, 2026. Isolated synthetic experiment. No resident, production runtime, private transcript or external model is needed.

## Reproduce

From this folder on Linux with Python 3.10+, NumPy (tested with 2.3.5) and a C99 compiler on PATH as cc, run `python3 pilot.py`. This regenerates results.csv and trace4.csv, trace9.csv and trace16.csv. The traces show the raw and fallback dialogue for ternary seed 11. The script stops on grammar, verification or native parity errors.

## What survives translation?

The first four bits specify the listener, whether the speaker is concerned, the action under discussion and whether to leave the choice open. The next three encode formal, warm and playful tendencies. The last three indicate institutional setting, closeness and solemnity. These are synthetic controls. Concern is part of the message. Humor can vary. A change from permission to obligation is always an error.

All 128 utterances have a unique seven-bit reading in a deliberately closed grammar. The inverse is a lookup over rendered strings. Verification rejects unknown text and checks the four required bits. Exhaustive single-bit mutations test which changes pass. The three expressed style bits do not identify the underlying personality uniquely. Exact recovery here concerns the grammar alone. A successful check cannot guarantee pragmatic appropriateness.

The classical policy defines the labels. Formality follows preference or setting, warmth requires closeness, and solemnity inhibits humor. This oracle has perfect scores by construction. Some combinations are intentionally awkward. The network predicts seven phrase choices in parallel. It has no vocabulary learning, sequence generation, LoRA or natural-language understanding. Binary trait inputs test direct conditioning only.

## Design and readout

All 16 frames occur with 32 even-parity trait/context pairs for training and 32 odd-parity pairs for testing. No pair crosses the split. The words and component values are familiar. This tests recombination only. Parity makes a missing bit inferable from the others within a split, so the blind arm is a diagnostic, not a causal effect estimate.

A ten-input tanh network has 18h+7 parameters. Each run uses 400 Adam updates at 0.02 with batches of 128, same initialization and sample order across formats per width and seed. Training uses NumPy float64 shadow arithmetic. fp32 labels the unquantized reference with estimated FP32 storage. 127 and 7 denote symmetric INT8 and INT4 fake quantization. trit uses absmean ternary. All three use per-matrix scales and straight-through updates with floating activations. blind masks traits in the unquantized reference. No tuning. Width 9 and copy were added after seeing the first results. This is exploratory.

Each row counts successes out of 512. Meaning requires all four protected bits, style all three expressive bits, joint all seven. On failure the verifier substitutes the correct frame with neutral style. Delivered joint counts exact matches after that substitution. The copy rows reuse the same predictions but carry protected fields around the network before rendering. This is a paired intervention, not a retrained smaller model.

Weight bytes include biases and scales at four bytes each and separately rounded matrix payloads. They exclude code, grammar, working memory and headers. Only ternary payloads were actually packed. C99 parity covers all nine ternary models and 4,608 held-out predictions. Other formats run in Python. Zero error entries for other arms mean unmeasured.

## Observations

Width 16 ternary averaged 423/512 joint (sample SD 41.22), with 38 semantic failures per seed. Copy yielded 459.67/512 (SD 32.02) with no semantic failures. Seed 11 input 0001110100 changed permission to obligation. Width 9 INT4 averaged 511.67/512 (SD 0.58) at 149 estimated bytes against 155 for width 16 ternary. Width 16 unquantized, INT8 and INT4 were perfect. The corresponding blind model averaged 216.33/512. The rule solution already solves this benchmark. Keep explicit fields and test learned expression only where rules struggle.

## Proposed next experiment, freeze before collecting results

Use 120 independently authored six-turn situations across 12 topic families. Assign eight whole families to training, two to validation and two to a sealed test. Keep paraphrases, characters and conversation histories grouped. Cross each test situation with matched trait swaps, including unseen profiles. Include corrections, denials, uncertainty, time, attribution, requests and refusals. Two annotators independently mark the protected propositions and permissible implications before generation. Adjudicate disagreements. Allow clarification when the input is ambiguous.

Compare a classical grammar, history alone, explicit frame alone and history plus frame. Within the last arm compare direct trait inputs, FiLM and weighted low-rank adapters against masked and shuffled traits. Start with 5, 16 and 32 continuous controls. Sweep one at a time across five levels while holding situation and memory fixed. Measure monotonicity, unintended changes to other traits and whether a solemn setting suppresses humor without changing factual content. Keep generic dialogue quality separate from character recognition.

Start a byte-level sequence generator at 100K and 1M parameters. Escalate to 10M, 50M and 200M only if needed. First select conditioning on validation at full precision. Then compare INT8, group-64 INT4 and ternary QAT at equal parameter and matched total deployment budgets. Use identical examples, equal tuning budgets, at least three seeds and both width and depth variants. Count the encoder, verifier, retrieval data, adapters and authored language assets. Benchmark peak RAM and latency on target hardware.

Use blinded independent readers for meaning, autonomy, naturalness and character preference. Hide names and randomize order. Audit accepted corruptions and rejected valid paraphrases separately. Report pre-repair and delivered scores, abstentions, repetition and six-turn consistency. Bootstrap paired differences by situation, not by turn. Proposed screening gate is zero observed autonomy reversals, at least 99% raw protected-frame accuracy and a lower 95% confidence bound above 50% for naturalness preference against rules. Expand independent test situations before claiming reliability. If no neural arm clears the gate, retain rules. A size reduction requires a smaller conditioned generator to match the larger history-only control on held-out dialogue within prespecified margins (one percentage point for meaning, five for preference). Otherwise report the question unresolved.

Related methods include [personality sliders](https://proceedings.mlr.press/v306/hoppe26a.html) and [weighted adapter fusion](https://aclanthology.org/2026.findings-emnlp.1626/). The structural translation analogy motivates the test. It supplies no evidence about the minimum model size.

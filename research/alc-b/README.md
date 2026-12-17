# ALC-B local paired pilot

This track extends [ALC-001](https://github.com/Azimn/The-Doctor-Lives/issues/137). Track C owns dedicated dialogue engines. The source and installed baseline are Pretorius V1.0 at 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0. Use the qualified WSL Python environment, donor, Stage 1 foreground checkpoint, and Windows Ollama Gemma installation. The four visitor messages come directly from the preserved return-visit runner. Every integrated condition starts with an independent filesystem copy and uses the subject-only delivery path. All conditions use greedy generation capped at 64 tokens and a 35 second HTTP limit; that limit differs from the shipped subject transport default. The WSL CPU and native Windows backends confound cross-model latency. Exact request bodies, raw replies and disposable state are retained locally. Public results retain complete generated and delivered words, prompt hashes, model settings, receipt checksums and model allocation snapshots. Allocation after inference is not peak process RSS.

| Arm | Access and output |
|---|---|
| Original small / original Gemma | Admitted subject narrative as sole prompt, original first-person governor and durable file sink. Gemma thinking disabled throughout. |
| Specialized | SmolLM2 expresses one actually admitted feeling through an isolated diagnostic channel. Gemma gets the admitted first-person material, explicit visitor role, attributed earlier turns and a communicative instruction. Only Gemma's reply goes to the original governor and sink. The two channels share the subject frame. The SmolLM2 wording is never recycled as experience. |
| Standalone | Same Gemma, instruction, initial persona material, visitor sequence and yoked specialized frames, with its own conversational transcript. No live brain or world. Emitted-speech lines matching the test filter are removed from the yoked frames. Later exposures may contain other downstream effects. The standalone sink displays raw words. The existing governor also scores them offline. |
| Relaxed | Same integrated Gemma and admitted frame as original at ingress; a system instruction explicitly licenses natural conversation, disagreement and uncertainty. Persona and attribution instructions also change, so any difference is a combined prompt effect. Ownership, governor, and action authority stay in force. |

The integrated receipt records one admitted visitor message and one host-confirmed emission. The observer checks both against the turn key. The between-visit world runner supplies three opportunities and records its resulting trajectory. These observations can establish actual memory writes and state advance. A psychological or motor effect of a particular reply requires a separate intervention. Standalone output is never supplied to a live subject.

## Replay

On the local WSL host, from the research checkout, use a fresh absolute WSL results path. Supply the renderer kit, donor, and trial at the launcher paths (edit local paths if relocated). Native Windows Ollama must be running. The launcher reserves port 11440 for the local SmolLM2 backend. Run the held-out probes while that same backend is available. Keep the generated checkpoint directories and full prompts private.

```sh
export PRETORIUS_PHANTA_DONOR="/path/to/verified/Phantasmagorium_v0.5_Cabinet_of_Fancy_Complete.zip"
bash tools/run_alc_b.sh /var/tmp/alc-b-new
ALC_B_BUDGET_ONLY=1 bash tools/run_alc_b.sh /var/tmp/alc-b-budget
python tools/export_alc_b.py /var/tmp/alc-b-budget research/alc-b/budget
python tools/export_alc_b.py /var/tmp/alc-b-new research/alc-b
```

The three independent paired Expression probes test whether one acquired stance can be put into words with the speaker, target, uncertainty and force preserved. Score the actual raw spans. A grammatical pass alone cannot qualify Expression. For conversation, score speaker attribution, relevance, return-visit repair and unsupported additions across the interaction. External blind ratings and additional held-out visits are needed for the ALC-001 advancement thresholds.
## Findings from the matched return visit

All five arms completed four turns. All 20 generations reached the 64-token ceiling. Across the four live ANIMUS arms, all 16 sink receipts matched the exact delivered speech. Each turn created one visitor communication and one confirmed utterance in its own trial brain. All four independent worlds chose the same sequence over 80 source ticks: move to library (3), return to laboratory (3), work (74). No comparative change in chosen world behavior was observed. The standalone condition maintained its own conversation and had no world or authenticated speech memories.

| Condition | Governor replacements | Exact repeated deliveries after first occurrence | Mean conversation inference, seconds |
|---|---:|---:|---:|
| Original SmolLM2 | 0/4 | 0 | 2.26 |
| Original Gemma | 4/4 | 3 | 3.52 |
| Specialized | 0/4 | 2 | 2.98 |
| Standalone | No active governor | 1 | 2.96 |
| Relaxed conversational instruction | 0/4 | 3 | 2.74 |

The separate small-model Expression call in the specialized condition averaged another 0.59 seconds. The native service reported 1,409,957,231 bytes of Gemma model residency, all attributed to VRAM. The WSL service reported 382,027,692 bytes for SmolLM2 with zero attributed to VRAM. These service-reported snapshots do not include all host or GPU memory or establish peak use.

**Speaker attribution and repair.** Original SmolLM2 took up the visitor's original folio preference in its own voice three times on turn one. At turn four it presented a composite as a visitor quotation, joining the first visit's folio preference to the return visit's question. The original Gemma raw replies consistently addressed the subject as “you” or narrated the scene. All four became the same delivered fallback. In the specialized condition the first reply was byte-identical to standalone Gemma's first reply. The specialist repeated its first reply on turn two, and repeated its third reply on turn four. At the point where the visitor inverted their position, its description included “the scent of ozone,” a sensory detail absent from the admitted frame. Standalone correctly quoted the clarification on turn two but reached its length limit before answering. The relaxed instruction produced the identical spectacles-and-gas-lamps passage on four different turns. No arm explicitly repaired the reversed claim. An omitted correction is recorded separately from a false quotation. These observations are an unblinded transcript review.

**Consequences.** The test shows that a fluent unsupported detail can pass the linguistic governor, reach a real sink, and be retained as something the individual said. The emission receipt attests to speaking those words. It does not authenticate smelling ozone, flickering lamps, or a change in interpersonal belief. Repetition here means identical wording across different legitimate turns, not an extra receipt for the same turn.

**Failed attempts.** A shell-argument error stopped the first launcher before inference. The next attempt delivered two turns per integrated arm, then missed the bundled Node.js runtime and failed the between-visit advance. Its yoked standalone control consequently exhausted its available frames. The partial records are under failed-launch. The primary five-arm run started from fresh copies with the bundled Node.js on PATH. A shell read error at the supplemental probe invocation occurred after completion and source verification of the primary matrix; supplemental probes were launched separately.
## Independent Expression and model-size checks

On three additional admitted lines, neither model produced a complete, directly speakable, source-faithful response on any of the three. SmolLM2 turned uncertainty about Rosa into a confident invented artist biography. It embellished wariness of the Creature with a legend and turned a slight impulse into years of longing. The governor accepted two of those three raw outputs. Gemma offered an editor's menu on all three; some options preserved the intended meaning, but the whole response addressed someone composing prose. The governor accepted one. A no-model control emitted each already-owned line verbatim and passed the form gate on all three. That control measures preservation only. It supplies no evidence for generative voice, engagement or generalization to new frames.

Replaying the four specialized conversational requests on SmolLM2 produced a verbatim echo of the visitor's initial question, two reconstructed-history passages, and a final blend of frame material and the question. No response repaired the reversal. These frozen replays were never delivered. The separate 128-token condition doubled only the Gemma output allowance on the original integrated path. All four responses exhausted 128 tokens and all four became the governor fallback. Mean generation time was 4.84 seconds. Adding budget alone failed on this encounter.

**Decision.** Keep the conversational faculty experimental. It changed observable form, but failed the return-visit task, introduced unsupported descriptions, and showed no transferable advantage over standalone Gemma here. Keep SmolLM2 eligible for bounded Expression; the unconstrained paraphrase task exposed substantial errors even on a single line. Use verbatim owned Expression as the minimum-cost fidelity control. No LLM size is established as necessary or sufficient for believable conversation. The next discriminating comparison is to hold the latest visitor question and speaker labels constant, mask irrelevant repeated scene descriptions, and separately vary output budget. Compare the same unlabelled encounters with Track C using the ALC-001 scoring protocol. Independent human ratings, held-out dialogue scenarios and causal attribution of behavior remain open.

### Evidence

- [Five-arm raw and delivered turns, bounded probes and frozen replays](results.json)
- [128-token condition](budget/results.json)
- [Partial infrastructure-failure transcripts](failed-launch/results.json)
- [Unlabelled conversations for independent reviewers](blind-encounters.md)
- [Source, checkpoint manifest digest and runtime versions](manifest.json)

The local source manifest was checked before and after each completed matrix. Replay requires the verified private Stage 1 checkpoint and donor kit. Speech, model outputs, code and measurements are published here; redistribution rights for the source materials are still open. The review key stays local. One historical scenario, one trajectory per arm, greedy decoding, separate inference backends and post-treatment context differences limit inference. Random runtime keys and measured latency can differ on reproduction.

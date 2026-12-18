# CHIP-004 results and CHIP-005 qualification protocol

CHIP-004 finished: run 50174051962, job 154729365417, artifact 17172426766.
54 actual local model generations, 36 integrated governed speech receipts,
no integrity failures. All six conditions completed nine turns.

The 1.5B full-context model correctly recalled Finch in the third correction
turn, matching the upstream native-chat reference. But the preceding reply
wrongly claimed the visitor's bird was its own. The arrival exchange contained
an unnecessary self-introduction, the word User, and a fallback; two answers
hit the 64-token ceiling. The diagnostic regex missed these substantive
quality failures, so no naturalness gate is passed yet.

CHIP-005 keeps the entire existing admitted context. It compares the CHIP-004
format with a labelled JSON data message and an explicit attribution/brief
spoken-reply instruction. Neither arm promotes retrieved data to the system
role. Both use the same exact 1.5B checkpoint digest, temperature zero,
96-token ceiling, separate persistent brains and identical verified sinks.
This comparison tests the bundled formatting/instruction change, not the
separate causal contributions of each instruction. The historical 64-token
result is not a matched baseline for the 96-token conditions.

Nine development turns and twenty fresh qualification turns per arm.
No reference answers or scoring criteria are supplied to the renderer.
Both arms run all turns regardless of proxy scores. Manual scoring follows
the preregistered rubrics in chip005-holdout.json, with the identical corpus
for each arm. Milestone one requires 16/20 appropriate responses, zero
internal recitation or visitor echoes, improvement over the matched baseline,
and full custody checks. A successful workflow alone is not a quality pass.
The corpus is no longer unseen after this run; subsequent tuning requires a
new unseen evaluation. No production merge.

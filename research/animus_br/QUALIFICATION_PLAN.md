# ANIMUS qualification plan

Scope: ANIMUS only. Preserve the existing ten-organ mechanical gate and behavioral qualification requirements. No MINIMUS or certified V1.0 changes.

## Q1: Source identity and regression
Verify original source, exact donor hashes, and dependency identity. Run exact-head core CI; report passes, failures and skips separately. Verify that any offline kit predates only test or documentation changes, otherwise do not claim equivalence.

## Q2: Recovery integrity
Inspect interrupted checkpoints and the existing CASCADE ledger. Do not mark a failed or indeterminate wake completed or rewrite canonical evidence. If no authenticated reconciliation path exists, preserve the interrupted lifetime and start a fresh one. Record each returned host opportunity and fsync its receipt at a reconciled boundary. Never count unrecorded events toward the gate.

## Q3: Original longitudinal gate
Use tools/qualify_tower_life.py inspect_life and the original run_tower_life scheduler, with 100 source ticks per pulse, background waking every 100 source ticks, at least 3,000 recorded source ticks and no more than 300 host opportunities. Use the exact Phantasmagorium v0.5 donor. No supplied goals, actions or destinations. All ten organs, all existing supporting mechanisms, survival and acknowledged Expression must pass the original predicates. Save actual receipts, checkpoint and report. Partial runs do not qualify.

## Q4: Conversation and causal qualification
Reuse the existing fixed eight-turn intact/pressure-lesion protocol. Preserve actual raw and acknowledged responses; compare pressure response, responsiveness, continuity, initiative, repair, source fidelity, and non-assistant behavior. A governor fallback is not evidence of convincing conversation. Record independent blinded ratings before claiming character fidelity. Do not alter prompts or downgrade thresholds to pass.

## Q5: Decision
No promotion before applicable gates pass. Keep failures visible. Recover and integrate existing functions to repair defects; rerun unchanged acceptance criteria. Preserve exact source identity, runtime inputs, state and reproducible evidence. A blocked or interrupted run is incomplete, never a pass.

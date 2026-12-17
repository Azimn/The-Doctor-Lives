# Conversational quality recovery: three milestones

Status: research only; no production promotion on proxy metrics or CI success.

## Baseline, CHIP-003 (completed)

Run 50171327058, job 154719843890, artifact 17170237490.
All 36 real generations and verified emissions completed, 0/4 correction probes
succeeded. SmolLM2 cut all 18 responses at the 64-token ceiling. Qwen 0.5B cut
none but echoed visitor messages and recited inherited identity instead of
responding. Of 36 outputs, 32 include the inherited-description phrase.
A second prompt or a small model change alone was insufficient.

## 1. Natural conversational expression

1. Establish an actual upstream native dialogue baseline: Ollama /api/chat,
   Qwen2.5 0.5B and 1.5B Instruct, three three-turn encounters. Retain actual
   model outputs, model digest and request options.
2. Compare integrated native chat on the same messages, with current visitor
   explicitly in a user role and the same existing cognitive frame admitted
   by the governor. The current-only ablation tests whether other admitted
   material interferes. It is not a production candidate. Native reference
   uses its own conversation history, not Pretorius's state.
3. Inspect every spoken transcript for current-turn relevance, natural spoken
   form, appropriate responses to question types, and lack of role confusion.
   Before declaring a candidate, repeat with new encounters and a baseline
   comparison at the same model and settings. Require at least 80% appropriate
   answers in unseen 20-turn evaluation, no internal narration or visitor
   echoes, and no receipt/admission regressions. This is a proposed engineering
   threshold, not an established research standard. Human review is required.

## 2. Adaptive conversational understanding

1. Reuse existing dialogue and retrieval mechanisms that actually pass
   independent conversations. Diagnose which current-turn and prior-turn
   information actually arrives at the renderer.
2. Test corrections, coreference, questions about prior remarks, subject
   changes, visitor-owned facts versus self-beliefs, and different visitors.
   Compare full integrated context against direct native history and ablations.
3. Require novel correction cases, speaker attribution and subject-switch
   recovery at least 80% across 20 scored cases, no receipt regression; publish
   failures, including the simple native chat reference.

## 3. Experiential conversational development

1. Identify what successful dialogue enters the existing persistent brain and
   how relationships, beliefs and episodic memories use it.
2. Verify return visits, intervening unrelated dialogue and restarts with two
   visitors. Compare live memory, ablated memory and restored memory. Do not
   substitute transcript replay for persistence.
3. Require factual attribution across visitors and session restarts, durable
   correction of beliefs without fabricated experience, and causal evidence
   that memory changes the spoken answer. Keep naturalness independently scored.

## CHIP-004 boundary and reproduction

Official upstream chat API: https://docs.ollama.com/api/chat
No new dialogue engine or answer bank. CPU workflow pulls actual model tags.
The 0.5B digest prefix matches CHIP-003; first 1.5B discovery records its full
model digest for later reproduction. Each integrated turn follows governed
local_turn and a verified file sink, checked against receipt and memory records.
Full-context formatting changes the interface, not cognition or provenance.
Context remains untrusted user-role data; no additional external context or
private host fields are supplied. Neither role formatting nor the governor is
a prompt-injection security sandbox. No production files change.
CHIP-003 results remain available unchanged. CHIP-004 measures 54 real
generations, 36 integrated, 18 upstream-only. Proxy counts are not quality scores.

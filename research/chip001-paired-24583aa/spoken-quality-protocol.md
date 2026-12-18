# CHIP-003: spoken-dialogue quality pilot

Separate from the in-flight CHIP-002 run at 9b7f6aa. CHIP-002's default
instruction and conditions remain unchanged. This experimental adapter
only permits another trusted, fixed instruction to be supplied to the
existing donor renderer.

2x2 comparison: existing SmolLM2 135M versus Qwen2.5 0.5B Instruct
(Ollama tag qwen2.5:0.5b-instruct, expected manifest prefix a8b0c5157701,
398 MB Q4_K_M), crossed with original CHIP-002 focus vs its additional
spoken-only instruction. Source: https://ollama.com/library/qwen2.5:0.5b-instruct

Three three-turn encounters per arm, 36 fresh model generations total.
Same deterministic decode and 64-token ceiling, independent durable
brain states, no new retrieval mechanism, no fabricated answers, same
governor and receipt/memory contracts. The folio disagreement is a
familiar scenario; arrival and canary correction are new prompts.
Each transcript, including failures, is saved. Actual visitor and
delivered words are also printed in the Actions log.

Screening: fewer repeated, fallback, stage-marker and length-cut
responses, with no loss in correction recall or receipt integrity.
These are diagnostic proxies only. Review complete exchanges for
naturalness, relevance, attribution and whether the reply is actually
something the character would say aloud. Do not promote any candidate
on counts alone. The correction screen is just one scenario per arm.
If a result is negative, preserve it. No production merge.

# Expression: bounded conversational move segmentation

Owner-supplied Pretorius-2015-ordinary-dialogue-runs(1).zip SHA256 0224639d2988af655aa8ea2f1467c6ec0db6ddee194d8b57119bab46bf7b446e. Reviewed baseline summary, ordinary experiment README, fixed and adaptive raw JSONL, live visit and native control. The new candidate is not a response generator.

## Source evidence and architectural decision

Pretorius 2015 integrated baseline ba1ea86e30b281e0515f6ba74e5541926d07f57c: 235/240 repairs in the two reused adaptive visitor cohorts. Ordinary packet experiment remains 235/240; fixed author-known development diagnostic improves from 14/24 to 6/24. Separate live visit has five repairs in seven turns. All offline arms have zero model calls. The packet is effective in narrow situations but generalization is negative. The archive explicitly recommends handling independent moves, unresolved questions, compatible asides, genuine topic pivots and closures. Preserve these experimental distinctions; do not treat fewer generic repairs as proof of naturalness. No benchmark transcripts or private archive contents committed.

The native parser keeps exact contiguous byte ranges, with lexical flags for an unquoted question mark (1), quoted content (2), and selected contrast/conjunctive question splits (4). Bounded at 4096 bytes, 16 spans, eight quote levels. Explicit punctuation, a small abbreviation inventory, decimal protection, common conjunction-led questions and balanced ASCII/curly quotation handling; no claim of semantic clause identification. Conditional and negated declarations remain unaltered. A quote or question flag is not enough to assert speaker ownership, a fact, an action, or a cognitive interpretation. Ambiguous constructions may remain together; punctuation-free speech, Unicode sentence punctuation and general natural language parsing are not qualified. Invalid UTF-8, unmatched opening quotes, unsupported controls and overflow fail without publishing partial output. Caller retains the whole original input even if segmentation refuses. Do not split context into independent facts, lose negation, or treat all spans as independent moves.

## Observed local qualification

GCC and Clang strict C99 both passed 18 structural tests and nine refusal controls. First test attempt exposed a quoted sentence followed by a question being grouped together; fixed a conservative explicit-interrogative boundary after terminal quoted punctuation, then reran both suites. All 271 selected archive records reconstructed the exact input bytes, no refusals. Same corpus repeated across compilers, not independent samples.

| Archive candidate group | Turns | Spans | Multi-span turns | Multi-span repairs |
|---|---:|---:|---:|---:|
| Adaptive cohort 1 | 120 | 153 | 33 | 31 |
| Adaptive cohort 2 | 120 | 155 | 35 | 32 |
| Fixed diagnostic | 24 | 30 | 6 | 2 |
| Live visit | 7 | 13 | 5 | 4 |
| Total | 271 | 351 | 79 | 69 |

The archive replay establishes byte preservation and identifies lexical boundaries, not correctness of all boundaries or improved response quality. The current input corpus was available before writing the parser, not independent evaluation. No response was regenerated or scored. Source and test Git blobs match locally tested files: dialogue_moves.c d33f0fc36fd418950326525fa4f5fae7f1ca4754, dialogue_moves.h 3ecdc05f8a08f2a772c598ebdf8243fec0fc1a97, test_dialogue_moves.py 71f68162661fd4bb445a04a42331a8f012f85aa6.

Reproduce: python research/minimus/runtime/test_dialogue_moves.py --cc gcc --archive /path/to/owner.zip (repeat clang). Without archive runs structural controls. The common executable now includes a read-only diagnostic: minimus-lifecycle dialogue-moves UTF8_FILE. It emits offsets/flags only, opens no subject store, and explicitly denies admission and response generation. Native executable integration and existing runtime regression still require observed CI. No formal gate promotion.

## Next integration

Reuse the original 2015 authored contextual responders as a reviewed phrase inventory and continuation rules, not its separate SQLite identity, learned world or control authority. In the one canonical MINIMUS subject, bind turn segmentation to authenticated auditory acquisition and relevant owned memory. Track active topic, speaker and unresolved move references from the same subject history. Route understood spans through contextual Noesis; preserve an unanswered question instead of calling an entire turn solved. Pass only subject-authorized propositions to Expression and any optional Vernaculator realization; forbid semantic upgrades and arbitrary appended assertions. Reuse the existing acknowledged output and self-hearing journal. Compare same-input and independently authored adaptive visits, report per-move relevance, repeated repair, topic continuity, contradictory content and actual conversation quality separately. Require independent evaluation before promoting. No new LLM dependency, second brain, or changes to production V1.0.

## Observed CI

[Run 47713715613](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47713715613) passed both compiler jobs, including structural controls, common runtime build, and no-database diagnostic output verification. The private archive replay was local, not part of CI. Common brain-tests run 47713715492 was still in progress when checked; no full regression claim. No release gate change.

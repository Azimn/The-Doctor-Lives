# Expression selected participant experiment

Base aa1f8339d64a3c0b9e55517e6b69698a2ed5d955. Shared scene recall names the newest encountered actor. An offer to converse with another actor must not reuse that shared encounter as its answer target. Preserve shared appraisal; use the existing owned encounter recall with an exact named-offer constraint after the winner has been selected; append its memory ID to existing candidate and selected history and bind Expression preparation to that selected ID and addressee. No new memory store. Unknown offers retain prior non-reply behavior.

Local execution: actual extracted preparation SQL 3/17 baseline, 17/17 candidate; 6/6 selected encounter query controls, including participant switch and same-actor interruption. Existing extracted C99 delivery/ACK controls 58/58 GCC.

The complete GCC native lifecycle, fault control and min001 oracle were built with system PCRE2 and SQLite. The existing pinned founder bootstrap (reference 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0 and Tower provider 2e2ffb0658dea77da4b6cece1b783ad236bf30ff) initialized a fresh cartridge. The test_tower_two_speaker exercise now runs five independent copies of that cartridge. All five passed using the real lifecycle executable, separate cold processes, signed inputs, no post-initialization database mutations, and actual native score selection. Four delivery cases used durable written sink, authenticated ACK, forged ACK rejection, idempotent ACK replay and exactly one self-heard emission. The fifth selected rest, prepared no Expression intent and preserved both question intentions.

| Scenario | Winning offer | Delivered |
| --- | --- | --- |
| Rosa selected while shared recall names Henry | converse | Good day. I am rather tired at present. |
| Henry selected, prior Rosa question remains | converse | I heard your question, but I cannot give you a reliable answer. |
| Henry says Never mind before selection | converse | Good day. I am rather tired at present. |
| Henry selected over reading | converse .049807 vs read .034241 | I heard your question, but I cannot give you a reliable answer. |
| Fatigue displaces conversation | rest .100770 vs converse .049826 | No emission prepared. |

Rosa's event intention was defer, Henry's consider_reply. Exact eligible Henry reply consumed only Henry's question; interruptions prevented the older question from qualifying without falsely marking it answered. Competing offer regulation was calculated by the native engine from the signed observation, not assigned by the test. These are controlled signed speech inputs and controlled available offers, not spontaneous provider speech or natural multi-turn conversation. Offer-level competition is verified, not a general competing linguistic realization selector. The uncertainty answer is bounded existing behavior; the fallback after interruption is still generic and does not explicitly acknowledge the interruption. No claim of fluent dialogue or release qualification.

Reproduce from runtime: python test_reply_candidate.py certified_situated.h; python test_reply_custody.py certified_situated.h --helper certified_reply.h --cc gcc. The existing test_native_tower_acquisition.py invokes all five variants through test_tower_two_speaker.exercise. The standalone extracted founder bootstrap ran this exact exercise locally; the entire Tower acquisition suite and second compiler remain unverified. Native Tower CI must run before promotion.

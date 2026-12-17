# Native reply from a visitor's own prior question

`minimus-lifecycle certified-lab-recall-reply DB ACTOR` is a read-only, lab-only proposal. For the exact supported follow-up “What did I ask you before?”, it can quote the requesting actor's immediately superseded single question. It checks the current approach decision and same-actor source/memory/thought provenance. If there is no matching prior question, or the request is outside that narrow pattern, it proposes nothing. It neither establishes the truth of the quoted question's contents nor exposes what another visitor asked.

Two actors are given the identical follow-up after different earlier questions. A third actor without prior history is a negative control. The lab host then sends the native Rosa proposal verbatim through the existing written sink; the exact reply key is bound to her active event. It verifies the receipt, retries in a fresh process, and checks that Henry's question is unaffected.

Only the host authorizes actual delivery. This is one bounded, model-free callback, not open-ended dialogue, generalized recall, autonomous speaking, or a live Tower implementation. No model or donor integration was added.

Reproduce with the [certified waking suite](../2026-12-17-native-visitor-question-resume/README.md).

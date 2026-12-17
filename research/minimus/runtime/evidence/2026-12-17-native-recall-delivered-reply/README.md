# Native recall of a verified written reply

The same laboratory read-only reply preview now supports one further request: “What did you just say to me?” It looks only at replies explicitly linked to the requesting visitor's questions, selects the most recent eligible delivery, and compares the self-heard bytes with the existing acknowledged journal receipt before proposing wording. Its source is the delivered-utterance event and memory, not the visitor's earlier question. It does not emit, update the cartridge, or make a claim about what the visitor read.

The test starts from a native callback that the local test host actually committed to the written sink for Rosa. From identical copies, Rosa and Henry ask the same follow-up. Rosa's proposal must quote the exact words that were written to her and cite that self-heard event. Henry has no outgoing receipt of his own and must not receive Rosa's words. Both probes check the saved cartridge bytes. The earlier distinct-question, no-history, crash and cold-replay controls still run.

Reproduce with the [certified waking suite](../2026-12-17-native-visitor-question-resume/README.md). No live Tower delivery, open-ended dialogue, or new delivery authority is implied.

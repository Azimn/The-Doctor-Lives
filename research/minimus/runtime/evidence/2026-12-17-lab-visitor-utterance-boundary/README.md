# Native laboratory visitor utterance boundary

The previous native run returned `I hear Henry Frankenstein say: Have you seen Dr. Vale?` as the question. Its [readback](../2026-12-17-native-visitor-question-resume/single-question-boundary.json) captured the bug.

The laboratory lexical projection now starts after the exact `I hear <authenticated actor> say: ` wrapper when present. The persisted event and memory, authentication input, and SHA-256 still cover the full original text. Offsets remain UTF-8 byte offsets into the original, not offsets into a rewritten string. Nonmatching input is parsed without stripping a prefix. The provider-authored Tower path, actor authentication, and delivery authority are not changed. The change applies to new acquisitions; it does not rewrite historical records.

The certified waking suite now asks Henry's standalone question after a matched cold-wake scenario where Rosa already has the same question pending. Two extra cases test a multibyte utterance and an unrelated first-person lead-in. Existing quote, actor separation, immutable readback, and replay checks still run. This qualifies input to a potential reply, not successful reply delivery. Actual live Tower dialogue remains unverified.

Reproduce using the certified waking command in the [preceding test](../2026-12-17-native-visitor-question-resume/README.md). The Tower authored-input regression uses the 16-cycle prospective-life harness and [original provider verifier](../2026-12-17-tower-authored-visitor-spans/README.md).

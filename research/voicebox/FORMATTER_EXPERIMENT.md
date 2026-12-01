# VB-F01: independent linguistic formatter

Owner direction, 2026-12-01: VoiceBox is a complementary language tool, not
another organ, thinker, character, or cognitive controller. Prototype in
Python and test with a capable language model before targeting native C99.
It may be deployed separately from either cognitive engine.

## Scope

The host provides intended meaning and its speak/silence decision. The formatter
may transform phrasing, syntax, idiom, register and cadence, but must preserve
claims, uncertainty, attribution, negation, questions, commitments and
communicative purpose. New ideas belong upstream. Contextual rhetorical
form is permitted only if meaning survives. Missing thought content is a
cognitive limitation, not permission for VoiceBox to invent a position.

formatter.py is an independent standard-library Python prototype. A backend
call accepts system instructions and a bounded UTF-8 JSON packet, returns
proposed spoken words, and has no brain connection. The serialized packet and
output are each at most 4096 bytes. No backend invocation for host-selected
silence. Backend failures are not disguised as successful speech.

This contract narrows the earlier exploratory renderer that encouraged
intellectual elaboration. It does not replace the older adapter yet; both
cognitive branches remain untouched. A host can use this library without
importing Pretorius. General semantic and expressive fidelity require
evaluation; text shape validation is not semantic validation.

## First reference exercise

formatter_dev_cases.json contains six synthetic fixed inputs, two style
profiles, ten spoken reference realizations authored by GPT-6.2 in the
conversation, and two deliberate silent turns. No cognitive simulation or
external inference endpoint was run. The same author supplied the fixtures
and reference output; no blind judging or independent holdout was performed.
These are visible development examples, not evidence of generalization.
Inspect especially the informal social-boundary response: "Let's get back"
may sound more directive than the original preference. A fidelity reviewer
should flag and correct such subtle pragmatic changes, not simply award a
style score.

Local standalone checks on formatter.py passed paired-input invariance,
silence without backend invocation, eight malformed input cases and five
malformed output cases. These checks used mock backend output, not a live
model. Local source git blob: 1ba6e6aaf5bdcbfad3da1762e3ed67ac11497df6.
The committed full replay suite is reproducible with:
    python research/voicebox/test_formatter.py

## Next gates

Evaluate neutral paraphrase versus learned style and swapped profile on
identical host meanings. Include complex uncertainty, implied emphasis,
social register, mixed emotion, unusual idioms, interruptions, silence
and non-English data where supported. Judge semantic fidelity separately
from naturalness, distinctiveness, repetition and relevance. Use independent
blinded judges and new situation-family holdouts. A stylistic success cannot
compensate for a meaning failure. Do not require all speech to contain
first-person pronouns; speaker identity is bound by the host.

Train the general language faculty on diverse voices and semantic-preserving
rewrites, then condition it with compact per-speaker linguistic data. Compare
unconditioned, correct, mismatched and reduced style profiles. Use the prior
tiny specialist negative result, not its repeated thirty-example curriculum,
as a baseline. A native C99 packet implementation and actual compact model
must meet P99 footprint and latency requirements; a Python demonstration
or frontier model is a quality reference, not a deployment qualification.

# Native pre-rejoinder gate for a retracted answer

Pinned MINIMUS campaign: `f65ea7bc484a009e4b445bfb7cc02a1a691577bd`. The test links actual
`dialogue_moves.c` from that head (blob 45f821e811f369d1968397358f56d25343998a31);
the header is blob 3ecdc05f8a08f2a772c598ebdf8243fec0fc1a97.
[Pretorius 2015 donor trial and raw dialogue](https://github.com/Azimn/pretorius-2015/blob/5d9ae7f5db9633b17631fc46ddcbf9d87e51ed1c/evaluation/evidence/2026-12-18-compound-retraction/matched.json)
is the source of the nine replay inputs. The anchors are fixture metadata,
not claims of actual MINIMUS speech delivery or authentication.

At the existing location-rejoinder boundary, a second explicit revision,
qualified answer, quote, new question, malformed turn or missing
same-recipient anchor blocks the location route. Passing still requires
the original answer recognizer and normal provenance and delivery gates.
The guard cannot create any reply, record, correction, action or ACK.

## Executed

- 26 strict C99 checks with GCC 14.2, repeated with UBSan.
- Replayed the nine recorded donor inputs through the actual MINIMUS
  C99 move segmenter plus the new gate. The two unsupported confirmations
  the old donor delivered were withheld. The three clean grounded location
  or correction cases were still eligible. Four turns that had no
  applicable anchor were not intercepted.
- 14 fresh lexical controls and three explicit custody-metadata controls:
  wrong recipient, undelivered question, and missing event identifier.
  No model calls, SQLite writes or emitted speech were part of this run.

From `research/minimus/runtime`:
```sh
D=evidence/2026-12-18-donor-retraction
cc -std=c99 -pedantic -Wall -Wextra -Werror -O2 dialogue_moves.c "$D/reply_turn_guard.c" "$D/test_reply_turn_guard.c" -I. -o /tmp/minimus-retraction-check
/tmp/minimus-retraction-check
```

## Limits and next acceptance step

Intent hints are lexical, not a general language parser. Conservatism
can withhold valid compound answers, including reports of someone else's
speech and replies with a new question. The gate does not identify a
corrected location; do not score abstention as correct comprehension.
The current lifecycle only exposes the segmenter through its diagnostic
entry point. Before adopting the gate, bind the anchor inside the real
ingress/confirmed-delivery transaction and replay two interleaved
visitors across restart with verbatim outputs and empty rejected-write
receipts. Keep all existing C99, native-custody and human quality gates.
No current runtime defaults, campaign branch or release changed.

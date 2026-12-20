# MINIMUS: a reply is not necessarily an answer

Dec 20, 2026 02:10 Central scheduled research run. Isolated from the active campaign.

The previous controlled Tower run correctly let Pretorius say he could not give a reliable answer. Its recorded question, however, had the same `status=responded` and `resolved_tick` fields as a grounded answer. That status is useful for closing one speaking turn, but it cannot indicate whether a fact was established.

The native ACK transaction now records an explicit `answer_outcome` on the exact linked incoming question: `established` for an evidence-grounded reply (positive or negative), `not_established` for delivered uncertainty. This is an epistemic label for that reply, not a permanent truth claim or a new action authorization. Preview still writes no answer outcome to the question. It appears only when the exact written receipt produces owned self-hearing. New prepares carry `reply_outcome_version=1`; their replay requires the matching outcome. Pre-version prepares and ACKs still replay without gaining inferred labels. A missing legacy outcome must be treated as unrecorded, not inferred from `responded`.

## Executed evidence

- Six fresh CLI runs (three observations, same starting fingerprint in both code arms). Each uses an authentic completed Rosa Tower checkpoint, signed controlled Henry input, a separate competing Rosa question, and a real exact written sink. The question is “Are you tired?”; the observations yield the same three emitted lines in both code arms. The candidate alone distinguishes explicit tired/not tired from no reliable answer. A wrong ACK was refused, another process reopened the pending preview, and a cold ACK replay caused no second self-hearing. All three baseline receipts also replayed on the candidate without rewriting history. IDs are checked within each run, not required to match across separate runs.
- GCC C99 SQLite fixture: 59/72 on the prior helper and 72/72 with candidate, using the expanded same test suite. The 13 prior-helper failures are new disposition checks. GCC native Mnemosyne/P5/P6 controls passed (68, 36, 32, 68). Clang was unavailable on this computer.
- Two real 24-cycle Tower commands completed with the prior helper and the candidate. Both preserved all seven fork labels and exact full/sham/restored equality. Independent readback kept the same written topical reply and four repeat-only conversation actions with no emission or self-hearing in the quiet arm. The guard and unfiltered comparison outputs were unchanged. This exercises the existing world path; it does not count as natural question input.
- No proof of natural question handling, an open-ended dialogue, or response revision when new evidence arrives. Keeping the transport state `responded` does not retroactively answer the question or schedule a follow-up. Next: a second turn with new owned evidence, while retaining the earlier uncertain receipt and avoiding duplicate speech.

## Reproduce

This research branch includes the runnable sources. For a clean A/B from the protected campaign commit, run `bash reproduce.sh /path/to/new-scratch-dir` from the evidence directory. GCC, SQLite development headers/library, PCRE2, OpenSSL development headers, Python, Node, Git and unzip are needed. `outer-quote.patch` is the prior research base from b59b5c07c35e09d1fb39ca59ff115ac2120aabd0; `answer-outcome.patch` is this run's delta. The original protected campaign is pinned at a6a8d45d022be7a53f838b3b3c4344dd91c212be. No merge, rollout, or campaign mutation.

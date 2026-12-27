# Recoverable paired Tower trial: eight distinct pairs completed

Protocol frozen at aeecddf68de3db0e32867ec193ac04178c242c6b. Tested paired_resume.py Git blob fd00756039f39056dca63556a7812ef62d584a6b. Same hash-verified certified source kit, original Tower and sequential native bridge as prior tests. Linux x86_64 POSIX local overlay filesystem, GCC strict flags, OPENBLAS_NUM_THREADS=1. Only untouched two-pulse base copied; original NPZ SHA256 88bcc50b89f2135b7b0cf2a55feefa8768d22e3ada1df5988d8672becae9c12d. Entire base inventory and pinned source verified through final reopen. No reused interrupted treatment state.

Eight distinct committed pairs, not eight plus retries. 121 additional verified source ticks (127 cumulative including prelude); 8 situated and 8 abstract policy decisions plus 7 background recall policy decisions = 23 matched policy records. All exact chosen keys/triggers and semantic pulse receipts matched; all corresponding score comparisons passed frozen tolerance, max base absolute error 1.1979750719204318e-08, max final score absolute error 1.0547356335544045e-08. Seven background wakes, zero selected recollection reflections (policy selected continue); 16 native recurrent steps, 75 native score requests, zero scalar reinforcement calls in this trajectory. Both arms final neural tick 20, waking tick 27, memory count 121, verified owned-history count 141. Final max abs: v 4.76837158203125e-7; rate 5.21540641784668e-8; bias 0; W 3.725290298461914e-9; eligibility 2.2351741790771484e-8; motor W/b 0; probabilities 4.18076381847321e-9. All per-pair array/argmax and RNG comparisons passed. Matched UUID stream within pair, unforced real timestamps. Full per-arm files not expected to be byte-identical.

| Pair | Choice | Elapsed | Cursor | Source ticks cumulative | Wake | Neural | Waking | Memories | Owned history | Policy rows | Native score requests |
|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
|1|eat|10|12|16|yes|6|7|107|52|3|11|
|2|move_garden|3|16|19|no|8|9|109|63|2|10|
|3|walk|18|18|37|yes|10|12|111|76|3|9|
|4|walk|18|20|55|yes|12|15|113|89|3|9|
|5|walk|18|22|73|yes|14|18|115|102|3|9|
|6|walk|18|24|91|yes|16|21|117|115|3|9|
|7|walk|18|28|109|yes|18|24|119|128|3|9|
|8|walk|18|30|127|yes|20|27|121|141|3|9|

Fault controls applied while attempting pair 2. Exit 91 after first arm, recover pair 1; exit 91 after both comparisons and fsync but before rename, recover pair 1; exit 91 after rename and parent fsync, recover pair 2. Two unpublished staging attempts retained, never counted or adopted. Then pairs 3-8 executed in batches of two, revalidating full chain. Boundary hash chain (SHA256 of actual receipt bytes):

1 7167fd8d953b0332ec8cae788bcb9f3038e8a7f36a02f616f644eb75852877cd
2 2a929a6d74d2ec36103bb2034889fafa0f2fab26a9cf6df320cfc7fc492b4a7d
3 411e71951e54df79abbed4e1b4521fef6113bc5f6d85d80d74c17b06fd8c694a
4 da8df15ae1656fbd1b18548e5be3b27df27634a996608627118fcd744dbe4e05
5 5ee40f968ce1b6de41f854045899edabb0505e9ded566f2eab9f69358d4f6dd5
6 0fd91ca1fd337487e199bf191af49c1d1209a07bf5df8dda166c4082478317d5
7 43b35b5d98558b4d393a33053e120f036c9f38b956301a6130e6f06063f5e580
8 32f3cb99d7e6b02658d0e75547764e3a4269b172f8ab06319cb2f5cf4a51b607

Additional controls on copied trial: flip final NPZ byte -> boundary inventory mismatch; remove pair 4 -> boundary gap or invalid entry; acquire writer lock then attempt second writer -> BlockingIOError. Restore copied test data and validate original head unchanged; final zero-pair reopen verifies source/base. Local full per-boundary receipts/inventories and scratch states retained in execution environment; this checked-in report is a summary, not the underlying state archive.

Limitations: local process-crash testing, not physical power-loss; trusted directory and single cooperating POSIX writer, not cryptographic authentication or adversarial directory mutation. Full copies and rehash of all prior boundaries are intentionally research-only and not a bounded-memory production persistence solution. Prior stage directories require explicit cleanup; no auto-adoption. No revocation of unused lease in immutable completed boundary, expiry remains in copied state; this is not a live service. Source times are actual, not forced. No renderer, Phantasmagorium, selected reflection, or world scalar reinforcement in this trajectory. Repeated walk choices are genuine original policy behavior, not evidence of rich varied life. Separate sleep/feedback controls already passed; not rerun as part of this eight-pair trajectory. Historical state, full P99 benchmark, legacy target, and M0 inventory incomplete. No M2 advancement.

Run from verified kit with research scripts in place:
OPENBLAS_NUM_THREADS=1 python research/minimus/min001/paired_resume.py --root NEW_SCRATCH_RUN --base VERIFIED_COMMON_BASE --tower-source pinned-tower --pairs 1
Use --pairs 0 to verify chain without advancing. Fault option is test only; never use real state.

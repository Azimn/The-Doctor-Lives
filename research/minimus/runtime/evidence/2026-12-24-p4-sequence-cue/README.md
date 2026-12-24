# MINIMUS P4: sequence cues vs ordinary lexical retrieval, Dec 24 2026

Research-only native diagnostic following the 10:10 query-plane experiment. Cumulative source c3992f417bfca225d406a4b30e28b74395d96449 (recover source-increment.bundle from the previous context-contrast backup). Synthetic frozen Tower state at tick 279, 139 ordinary cycles. Seven previously reconstructed temporal roots exist; the first has no preceding action and was excluded. Six eligible roots, three matched arms each: exact nearest preceding observation, exact nearest action before that observation, and their concatenated sequence. These are deliberate retrospective source-text probes, not naturally selected recall cues. Do not interpret the root selected for analysis as a motor choice. No new action, memory, timecode or threshold was admitted. All retrieval uses the actual native certified code with a read-only connection per call, the same snapshot and the same 48-candidate capacity. Source selection independently matches memory to event kind/source/tick/text/evidence class/external flag; this is an event-grounded diagnostic, not a new custody authority. Native retrieval scope continues to enforce existing ownership.

## Results

| Arm | Roots in top 48 | Median root rank | Positive episode-context bonus |
|---|---:|---:|---:|
| Observation only | 0/6 | 167.5 | 0/6 |
| Preceding action only | 2/6 | 57 | 0/6 |
| Concatenated sequence | 1/6 | 159.5 | 0/6 |

The historical sequence contains discriminating information that the current bag-of-words retrieval does not exploit. Among event-grounded episodes with identical target action text and Tower family, exact preceding observation uniquely identifies 3/6 roots; exact ordered preceding-action+observation identifies 5/6. Three peer groups shrink: 3→1, 6→1, 6→2. The last remains ambiguous (two matching visits). This is retrospective exact-text uniqueness, not demonstrated ability to infer an episode from ordinary life, not a memory admission criterion. Direct rank improvements are confounded: all two action-only top-48 roots and the lone combined top-48 root have preceding action text identical to the target body. For the tick-4 root, all 48 action-only top results have the same generic action text; ranking does not establish which visit is recalled. The three roots whose preceding action has different text from the target never reach the top 48 in any arm. In the two newly unique sequences (ticks 8 and 16), adding prior action worsens rank from 177→179 and 158→161. No root receives an episode-context bonus. Thus adding longer strings, or boosting all same-text roots, is not a qualification fix.

Next: evaluate an opt-in structured association from a legitimately selected, owned preceding action *and* observation, with explicit peer ambiguity rejection, only when both cues genuinely apply. Do not infer those cues by scanning the desired root or conflate generated/recalled quotation with present observation. The host must first establish admissible cues in natural operation; an oracle lookup is diagnostic only. Keep P6D unqualified until selected spontaneous reconstruction generalizes with original controls.

Exact logical state digest checked before/after each of the 18 native retrieval calls and file hash before/after matches. Independent Python verifier recalculates chronological predecessors and peer counts from the unchanged source and checks all 18 arm inputs, root identities and top-48 coverage. Six rejection checks passed. Fresh 841 native Mnemosyne and 80 prospective assertions passed with SQLite 3.46.1. No production, donor or active campaign changes.

## Reproduce

Recover cumulative source by fetching base dce9d56ff93d29687df5870299103285598ac870, then fetch source-increment.bundle HEAD and detach c3992f417bfca225d406a4b30e28b74395d96449. In research/minimus/runtime:
```sh
U=$(sed -n 's/^LIFECYCLE_UNITS = lifecycle.c //p' Makefile)
gcc -std=c99 -O2 -ffp-contract=off -fno-fast-math -DMINIMUS_RUNTIME_SHA256 -I. -I"$SQLITE_HEADER" /path/to/sequence-cue.c $U -l:libsqlite3.so.0 -lpcre2-8 -lm -o sequence-cue
. /path/to/env.sh
./sequence-cue /path/to/synthetic-natural139/native.sqlite3 > raw.jsonl
python /path/to/verify.py raw.jsonl /path/to/synthetic-natural139/native.sqlite3
python /path/to/test-verifier.py raw.jsonl /path/to/synthetic-natural139/native.sqlite3
make -j4 PCRE2_MODE=system CPPFLAGS=-I"$SQLITE_HEADER" SQLITE_LIBS=-l:libsqlite3.so.0 mnemosyne-controls prospective-controls
```
Header from SQLite amalgamation 3550000 ZIP SHA256 c3408626159420e3096ff78825648787eb92e3e1250ecbae1ea096cfeb1fd782, linked SQLite 3.46.1. Original synthetic save remains private; no active world touched. Raw JSONL SHA256 e5c1731eb8074643c0d4f7af981d14b30d22d9e6debaf5f8466dbc1c06af56ed.

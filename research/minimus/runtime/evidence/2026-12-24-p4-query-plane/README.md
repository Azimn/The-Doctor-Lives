# Native P4 query-plane contrast, December 24, 2026

Research diagnostic only. Cumulative runtime c3992f417bfca225d406a4b30e28b74395d96449; the public branch carries evidence, not that cumulative executable. Following the prospective rank trace, ask whether the observed query's source-backed sensory prefix or the appended narrative/offer text actually supplies lexical evidence for historical temporal roots.

## Method

Six distinct persisted retrieval audits at ticks 267–277 from the frozen synthetic 139-cycle Tower save. Only queries beginning byte-for-byte with the same-tick lived observation, matched to its original event by source, kind, tick, evidence class and text, enter the experiment. The observations cover two distinct observation texts (garden and kitchen); these are repeated contexts, not six independent scenarios. For each audit, call the actual native certified retrieval once with full text, exact observation prefix, and remainder. All 18 calls use a fresh read-only connection to the same later frozen state at tick 279, with identical configuration and 48-candidate capacity. These are counterfactual ranking diagnostics, not re-executions of the earlier decisions, not natural recall. No source rewriting, no policy selection, no action execution.

## Executed outcome

| Measurement | Full | Observation | Remainder |
|---|---:|---:|---:|
| Sum of distinct native query terms per audit | 803 | 74 | 769 |
| Root occurrences with exact body lexical overlap (42 possible) | 42 | 12 | 42 |
| Root occurrences in top 48 | 0 | 0 | 0 |
| Median root rank | 172 | 178 | 144 |
| Root occurrences with positive episode-context bonus | 0 | 0 | 0 |

729 of 803 full-query terms appear only in the remainder (90.8% across these six audits). 30/42 root overlaps occur entirely outside the observation prefix. The remainder includes affordances, generated symbolic questions, associations and imagined/remembered quotations; it is not all fabricated or irrelevant. In particular, “adjoining”, “reached”, “room”, “sleep”, “slept”, “tower” appear in imagined/recalled text rather than the source-backed garden/kitchen observations. Removing the remainder improves rank of 12 garden-walk root occurrences, but no root reaches top 48. Only 27–33 of the top 48 IDs in full and observation-only runs coincide. The ordinary perception is repeated, and does not independently distinguish the specific prior episode. This is evidence against simply stripping all narrative or increasing lexical weight to qualify P6D. The next test should separate actual source-linked context discriminators and justified deliberate recall cues, keeping ordinary bodily perception, offers and imagined quotations distinct, with adverse peer-episode controls. Do not force a selected root to pass a target.

Native read-only logical digest identical before and after each call; source file SHA256 unchanged. Five verifier rejection controls passed. Fresh cumulative Mnemosyne 841 checks and prospective 80 checks passed on SQLite 3.46.1. No production behavior changed; P6D remains outstanding.

## Reproduce

Restore the prior cumulative source-increment bundle against base dce9d56ff93d29687df5870299103285598ac870 (c3992f417bfca225d406a4b30e28b74395d96449). In research/minimus/runtime:
```sh
U=$(sed -n 's/^LIFECYCLE_UNITS = lifecycle.c //p' Makefile)
gcc -std=c99 -O2 -ffp-contract=off -fno-fast-math -DMINIMUS_RUNTIME_SHA256 -I. -I"$SQLITE_HEADER" /path/to/query-plane.c $U -l:libsqlite3.so.0 -lpcre2-8 -lm -o query-plane
. /path/to/env.sh
./query-plane /path/to/synthetic-natural139/native.sqlite3 > native-query-plane.jsonl
python /path/to/verify-query-plane.py native-query-plane.jsonl /path/to/synthetic-natural139/native.sqlite3
python /path/to/test-query-plane-verifier.py native-query-plane.jsonl
```
Header from verified sqlite-amalgamation-3550000.zip SHA256 c3408626159420e3096ff78825648787eb92e3e1250ecbae1ea096cfeb1fd782; link SQLite 3.46.1, not 3.55 runtime. Source DB is synthetic and remains private. Raw JSONL SHA256 0ddabf83b3300167c452b5d1d7ec55d06def4e54a50478eb02213c6299673124. Summary carries exact observation IDs, terms, root ranks/hits, and top-four IDs. Initial harness attempts failed from binding the wrong prepared statement and reusing scratch while the source cursor was open. Corrected by explicit binds and a fresh separate connection per arm. No state was modified.

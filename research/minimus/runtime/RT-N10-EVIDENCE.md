# RT-N10 retrieval audit evidence (AS-004)

## Disagreements first: qualification failed

Pinned native revision `581af87ae480209b3fbff205d5452c51fbe1937c`. The same 27 cases as the recovered ranked_memory harness were exercised against the real Python reference, with the native retrieval component observed through an audit-only reader of the policy-bridge TEMP tables. **This is not a 27-case end-to-end `minimus-lifecycle policy-bridge` run.** The standalone component probe preserves the actual C functions and SQL but evaluates them independently of the cartridge admission and recurrent lifecycle. None of these exact fixtures met the pinned bridge's trigger plus laboratory-owner SQL gate. Six developed checkpoint copies were additionally refused by `rt10_owned`. Do not count these refusals as successful parity or fabricate native score arrays.

Both compiler reports are byte-identical. Of 26 retrieval cases: 4 exact matches, 16 disagreements, 6 native refusals. The 27th case is a mutation-injection control, not a retrieval pair; the snapshot probe returned success while a separate writer changed the canonical digest. This is a failed probe-level freshness control, not proof that the production lifecycle accepts a forged cartridge. With a second actual Python oracle call at `query=None, limit=48`, 16 of 20 returned cases match, 4 disagree, and 6 still refuse. This separates intended no-query/limit restrictions from retrieval fidelity errors.

### All nonmatching retrieval cases

`D/A`: direct/activated. Counts describe per-set ID membership and ordering, not action scores. Max errors compare common IDs; a blank means no common IDs. Full per-ID values, missing IDs, excess IDs and movement indices are in the accompanying JSON reports. Ordering is exact, absolute score tolerance is the preceding ranked-memory harness's `2e-15` (no relative tolerance).

| Case | Native/real counts D; A | Moved IDs D/A | Score errors D/A | Max absolute error D/A | No-query 48 |
|---|---|---:|---:|---|---|
| canon-conflict | 2/2; 2/2 | 0/0 | 1/1 | 1/0.9153 | PASS |
| zero-accessibility | 2/0; 2/0 | 0/0 | 0/0 | N/A/N/A | FAIL |
| Unicode-query | 5/5; 5/5 | 5/5 | 2/2 | 0.66666666666666652/0.66666666666666652 | PASS |
| owned-filter | 3/0; 3/0 | 0/0 | 0/0 | N/A/N/A | FAIL |
| salience-pinned-rehearsal-open | 3/3; 3/3 | 0/0 | 3/3 | 1.0000000000000002/1.0000000000000002 | PASS |
| signed-terminal-inhibition | 4/4; 4/4 | 4/2 | 1/4 | 1/1.0361899999999999 | PASS |
| depth-two-best-and-cap | 6/6; 6/6 | 6/6 | 3/6 | 1/0.9561099999999999 | PASS |
| dream-weighted-bonus | 3/3; 3/3 | 0/0 | 1/3 | 1/0.71999999999999997 | PASS |
| query-no-matching-seeds | 2/2; 2/2 | 0/0 | 0/2 | 0/0.15400000000000003 | PASS |
| full-tag-and-NUL | 4/4; 4/4 | 4/4 | 2/2 | 1/1 | PASS |
| inactive-transit-unowned | 2/2; 2/2 | 2/2 | 1/1 | 1/0.9153 | PASS |
| negative-limit | 1/0; 1/0 | 0/0 | 0/0 | N/A/N/A | PASS |
| unbounded-1300-records | 48/1300; 48/1300 | 48/48 | 0/0 | 0/0 | PASS |
| large-tick-exact-age | 2/2; 2/2 | 0/0 | 2/2 | 0.048571428571428488/0.048571428571428488 | FAIL |
| developed-0 | Refused / 30; refused / 30 | N/A | N/A | N/A | Refused / 33 |
| developed-1 | Refused / 30; refused / 30 | N/A | N/A | N/A | Refused / 31 |
| developed-2 | Refused / 30; refused / 30 | N/A | N/A | N/A | Refused / 32 |
| developed-3 | Refused / 30; refused / 30 | N/A | N/A | N/A | Refused / 32 |
| developed-4 | Refused / 30; refused / 30 | N/A | N/A | N/A | Refused / 32 |
| developed-5 | Refused / 30; refused / 30 | N/A | N/A | N/A | Refused / 31 |
| zero-accessibility [typed control] | 2/2; 2/2 | 2/2 | 1/1 | 1/0.91529999999999989 | PASS |
| owned-filter [typed control] | 3/2; 3/2 | 1/1 | 1/2 | 1/0.76129999999999998 | FAIL |

The matching original fixtures are baseline, tie-break, no-query-top-three and empty. The six developed copies contain the exact historical Small Tower checkpoint with an open `telos:native:tower:` commitment (`walk in my garden`). `policy_bridge.h:58` requires laboratory ownership value `1` plus an open concern/overdue commitment; `deliberation_retrieval.h:9` rejects Tower and Tower-prospective Telos sources. The probe executes the retrieval admission routine, which refuses those six. Oracle returned 30 direct and 30 activated rows for each at their original limit; no-query 48 returned 33, 31, 32, 32, 32, 31 respectively. No native scores were produced. Their exact original data were not changed to make the port admit them.

## Provenance and method

Native files retrieved from the pinned Git object and verified with `git hash-object` after local recovery:

| File | Git blob |
|---|---|
| `runtime/policy_bridge.h` | `8f3b81bb21d4fe651d68a04a2722a64ffba95162` |
| `runtime/deliberation_retrieval.h` | `1ccc4a2a06f9532ead3fb347f759044a1deea346` |

The branch had already advanced to `cc28cec4e3bb78440d3fbfadc5d5db588d24e8cf` when inspected; this audit deliberately retains `581af87`. Its Python `cognition.py`, `history.py`, `store.py` and `tower_ipseity.py` blobs equal the earlier test's exact original source commit `73b4678924ba48ace79f59d3b55728012dd24528`. Local source recovered from `pretorius-v1-codex-handoff.zip`, with the following Git blobs independently verified against the original tree:

| Oracle source | Blob |
|---|---|
| cognition.py | 5d905717a71ec3b403461e8ed667f7b05301e772 |
| dream_retention.py | dffef284f2227bd2670a3a9b7878acff49e44842 |
| first_person_governance.py | 9a744cbc78d64585f1cb1344787cefd442a1cfe2 |
| history.py | 859f7b6d64511e9acf870bac21a5745e3bcf3b95 |
| phenomenology.py | b7b3afea80187438bef3480bb114880751445599 |
| store.py | 921391b1bd78a9bc5335d6dbf09050c293f41974 |
| tower_ipseity.py | e062da66c0970d4a10230fd07ce306d8bac8e2d0 |

Recovered `test_ranked_memory.py` SHA-256 `73b0166d7d4e3c898091dd617ec81abced0fe4554710cb173ddaddbff76ab655`. `Pretorius-73b46789-Tower-interrupted-evidence.zip` SHA-256 `c6c5298882fcbe87fcbbfb67c9543246ac6617503f8766a9d17fbc1cd4f319dd`; original `trial/doctor/brain.sqlite3` used via the original backup-based fixture function. The previous harness is parsed to reuse its exact fixture-building functions, inventory, and six checkpoint copy/conflict variants; only the comparison driver is replaced. No reference scoring algorithm was reproduced. The oracle calls `PretoriusBrain._ranked_memory_sets(limit, query=query, audit=False)` and a separate same-scope oracle `limit=48, query=None`. The original source file defines retrieval at `cognition.py:662`, ownership at 674, query tokens at 677, owned propagation at 710 and integer age at 652.

`generate_probe.py` checks both pinned native blobs, extracts the exact helpers and SQL statements from `policy_bridge.h:5-41,60-61,73,77` and includes the unchanged `deliberation_retrieval.h`. It executes `rt10_owned`, the same direct retrieval SQL, and `rt10_spread`, in one read-only SQLite main-database transaction, and reads the real TEMP scores with 17-digit round-trip precision. The gate is reported separately. The original policy-bridge output reports only IDs; exposing TEMP table scores through the probe avoids production modifications. The unused policy selection JSON helper is an aborting stub and is never called. The local full Git clone was blocked by DNS; therefore this is component execution, not a fresh build of the complete PCRE2/checkpoint/custody executable. Existing full-runtime CI for this pinned revision is reported separately. No RT-N10 file was changed in the repository.

## Negative controls

Empty returned both sets empty. The inaccessible dream was excluded by the native accessibility calculation, but its fixture still failed due to two non-owned rows being admitted. Inactive and canon-suppressed rows were excluded from direct retrieval in the relevant fixtures, but the query-seed/score differences remain. Both typed controls were exercised. For the mutation case the older ranked_memory callback does not exist in RT-N10; the separate audit probe opens a read transaction, computes TEMP results, signals readiness, then a second connection performs the original update to memory `a` before output. Both returned exit 0 with a changed canonical digest. Record that freshness failure precisely; it does not exercise lifecycle custody, a hash-reseal attack or the original callback API. All 26 ordinary cases (including refusals) preserved the canonical digest. The six Tower refusals are intended scope limitations, not parity successes.

## Proposed fixes (not applied)

First, match the reference's owned memory admission in `policy_bridge.h:77` (`cognition.py:674-676`), and apply the same allowed-memory graph boundary as `cognition.py:710` in `deliberation_retrieval.h:32-64`. This addresses the no-query ownership disagreements and prevents excluded rows from seeding or mediating activation where the reference forbids it. Use original typed ownership validation rather than trusting a plane flag alone. Second, compute integer tick differences before conversion to double in `policy_bridge.h:33-39`, and preserve integer dream age/anchor arithmetic in `deliberation_retrieval.h:21-26`. At tick 2^60, native both scores are 0.804 versus original a=0.7778461538461539, b=0.7554285714285716. Third, if general retrieval is explicitly authorized, add exact semantic-subject query tokenization (including length-aware UTF-8/NUL), tag overlap and matching seed selection, and a configurable clamped limit. Retain the current no-query-only behavior as a declared scope until that work is qualified. Fourth, qualify Tower/Tower-prospective Telos reacquisition separately against authentic prior decision and history provenance; do not weaken the current refusal. Define a custody-aware freshness/control contract for the lifecycle instead of assuming the older callback exists. Existing CI additionally failed its mixed `live-run` test; a later branch commit modifies scratch table handling but was excluded from this pinned audit.

## Commands and environment

Python 3.13.5, Python SQLite 3.46.1, NumPy 2.3.5, SciPy 1.17.0. GCC 14.2.0 and Clang 17.0.0. Local executable sizes 30848/30904 bytes are probe-only, not native runtime footprint. No RSS or wall qualification is claimed in this audit.

Reproduction assumes the recovered archives unpacked at `oracle/source-runtime/` and `checkpoint/`, the original harness at `/mnt/data/files/test_ranked_memory.py`, and the verified headers and scripts in the current directory.

```sh
python generate_probe.py
for cc in gcc clang; do
  "$cc" -std=c99 -O2 -Wall -Wextra -Werror -Wno-unused-function -pedantic -ffp-contract=off -fno-fast-math probe.c -lsqlite3 -lm -o "probe-$cc"
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 python audit.py "$cc" > "$cc.log" 2>&1
  echo "exit=$?" >> "$cc.log"
done
```

Full reports `gcc-report.json` and `clang-report.json` are byte-identical, SHA-256 `71b42392507aaba1e156186e2c1142794c3fe04c422645fb9ab8838f5304079a`. They include the ordered direct/activated native and oracle arrays, original and no-query comparison for every returned case, all mismatching IDs and scores, and the six refusal outputs. Both return code 1. No test was adjusted to pass.

## Existing pinned full-runtime CI (not the 27-fixture probe)

[Run 47008850249](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47008850249): both compiler jobs failed `Compare read-only native no-query deliberation scoring` at `test_rt_n09_bridge.py:162`, `live-run` exit 2. GCC job 143921129045; Clang job 143921129517. This is separate from the local component differential. Brain-tests run 47008850216 passed. The existing pinned CI compares to its own earlier original oracle, not this 27-case corpus.

## Not done

- End-to-end execution of all 27 through the sealed `minimus-lifecycle policy-bridge` CLI, including actual custody and lexical admission; the component probe is not a substitute for this qualification.
- Native score comparison for six refused Tower checkpoint copies; no results exist on the native side.
- Full no-query ownership parity, correct integer age calculation and graph restriction; these are demonstrated defects in the component audit against the real reference.
- General query retrieval, arbitrary/negative result limits, Tower and Tower-prospective Telos reacquisition; the stated scope remains no-query-only and limited laboratory Telos.
- Original callback-style mutation rejection at the lifecycle boundary, exact suppression set as an independent exported native field, resource qualification, and any formal milestone promotion.
- No fixes applied; no RT-N10 implementation changes.

## Raw compiler and comparison output

### GCC build (verbatim captured log)

```text
+ gcc --version
+ head -1
gcc (Debian 14.2.0-19) 14.2.0
+ gcc -std=c99 -O2 -Wall -Wextra -Werror -Wno-unused-function -pedantic -ffp-contract=off -fno-fast-math probe.c -lsqlite3 -lm -o probe-gcc
```

### GCC audit (verbatim captured log)

```text
Reference: /mnt/data/rt10-audit/oracle/source-runtime/doctor_lives/__init__.py
Native headers: 581af87ae480209b3fbff205d5452c51fbe1937c
Oracle: 73b4678924ba48ace79f59d3b55728012dd24528
Probe: /mnt/data/rt10-audit/probe-gcc SQLite Python 3.46.1
PASS baseline: query='' limit=10000 sql_gate=0 digest=unchanged; direct native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=0 max_abs=0.0; activated native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=0 max_abs=0.0; no_query_48=PASS
FAIL canon-conflict: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=1 max_abs=1.0; activated native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=1 max_abs=0.9153; no_query_48=PASS
FAIL zero-accessibility: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=2 oracle=0 missing=0 extra=2 moved=0 score_errors=0 max_abs=None; activated native=2 oracle=0 missing=0 extra=2 moved=0 score_errors=0 max_abs=None; no_query_48=FAIL
  SAME-SCOPE direct native=2 oracle=0 missing=0 extra=2 moved=0 score_errors=0 max_abs=None; activated native=2 oracle=0 missing=0 extra=2 moved=0 score_errors=0 max_abs=None
PASS tie-break: query='' limit=10000 sql_gate=0 digest=unchanged; direct native=5 oracle=5 missing=0 extra=0 moved=0 score_errors=0 max_abs=0.0; activated native=5 oracle=5 missing=0 extra=0 moved=0 score_errors=0 max_abs=0.0; no_query_48=PASS
FAIL Unicode-query: query='I have this account in mind, without claiming I witnessed it: “KELVIN abcİ café”' limit=10000 sql_gate=0 digest=unchanged; direct native=5 oracle=5 missing=0 extra=0 moved=5 score_errors=2 max_abs=0.6666666666666665; activated native=5 oracle=5 missing=0 extra=0 moved=5 score_errors=2 max_abs=0.6666666666666665; no_query_48=PASS
FAIL owned-filter: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=3 oracle=0 missing=0 extra=3 moved=0 score_errors=0 max_abs=None; activated native=3 oracle=0 missing=0 extra=3 moved=0 score_errors=0 max_abs=None; no_query_48=FAIL
  SAME-SCOPE direct native=3 oracle=0 missing=0 extra=3 moved=0 score_errors=0 max_abs=None; activated native=3 oracle=0 missing=0 extra=3 moved=0 score_errors=0 max_abs=None
FAIL salience-pinned-rehearsal-open: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=3 oracle=3 missing=0 extra=0 moved=0 score_errors=3 max_abs=1.0000000000000002; activated native=3 oracle=3 missing=0 extra=0 moved=0 score_errors=3 max_abs=1.0000000000000002; no_query_48=PASS
FAIL signed-terminal-inhibition: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=4 oracle=4 missing=0 extra=0 moved=4 score_errors=1 max_abs=1.0; activated native=4 oracle=4 missing=0 extra=0 moved=2 score_errors=4 max_abs=1.03619; no_query_48=PASS
FAIL depth-two-best-and-cap: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=6 oracle=6 missing=0 extra=0 moved=6 score_errors=3 max_abs=1.0; activated native=6 oracle=6 missing=0 extra=0 moved=6 score_errors=6 max_abs=0.9561099999999999; no_query_48=PASS
FAIL dream-weighted-bonus: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=3 oracle=3 missing=0 extra=0 moved=0 score_errors=1 max_abs=1.0; activated native=3 oracle=3 missing=0 extra=0 moved=0 score_errors=3 max_abs=0.72; no_query_48=PASS
PASS no-query-top-three: query='' limit=10000 sql_gate=0 digest=unchanged; direct native=5 oracle=5 missing=0 extra=0 moved=0 score_errors=0 max_abs=0.0; activated native=5 oracle=5 missing=0 extra=0 moved=0 score_errors=0 max_abs=0.0; no_query_48=PASS
FAIL query-no-matching-seeds: query='nonexistent' limit=10000 sql_gate=0 digest=unchanged; direct native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=0 max_abs=0.0; activated native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=2 max_abs=0.15400000000000003; no_query_48=PASS
FAIL full-tag-and-NUL: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=4 oracle=4 missing=0 extra=0 moved=4 score_errors=2 max_abs=1.0; activated native=4 oracle=4 missing=0 extra=0 moved=4 score_errors=2 max_abs=1.0; no_query_48=PASS
FAIL inactive-transit-unowned: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=2 oracle=2 missing=0 extra=0 moved=2 score_errors=1 max_abs=1.0; activated native=2 oracle=2 missing=0 extra=0 moved=2 score_errors=1 max_abs=0.9153; no_query_48=PASS
FAIL negative-limit: query='' limit=-3 sql_gate=0 digest=unchanged; direct native=1 oracle=0 missing=0 extra=1 moved=0 score_errors=0 max_abs=None; activated native=1 oracle=0 missing=0 extra=1 moved=0 score_errors=0 max_abs=None; no_query_48=PASS
FAIL unbounded-1300-records: query='flask' limit=1300 sql_gate=0 digest=unchanged; direct native=48 oracle=1300 missing=1252 extra=0 moved=48 score_errors=0 max_abs=0.0; activated native=48 oracle=1300 missing=1252 extra=0 moved=48 score_errors=0 max_abs=0.0; no_query_48=PASS
FAIL large-tick-exact-age: query='' limit=10000 sql_gate=0 digest=unchanged; direct native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=2 max_abs=0.04857142857142849; activated native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=2 max_abs=0.04857142857142849; no_query_48=FAIL
  SAME-SCOPE direct native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=2 max_abs=0.04857142857142849; activated native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=2 max_abs=0.04857142857142849
PASS empty: query='' limit=10000 sql_gate=0 digest=unchanged; direct native=0 oracle=0 missing=0 extra=0 moved=0 score_errors=0 max_abs=None; activated native=0 oracle=0 missing=0 extra=0 moved=0 score_errors=0 max_abs=None; no_query_48=PASS
ERROR developed-0: native exit=2 probe refused: not an error
ERROR developed-1: native exit=2 probe refused: not an error
ERROR developed-2: native exit=2 probe refused: not an error
ERROR developed-3: native exit=2 probe refused: not an error
ERROR developed-4: native exit=2 probe refused: not an error
ERROR developed-5: native exit=2 probe refused: not an error
FAIL zero-accessibility [typed control]: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=2 oracle=2 missing=0 extra=0 moved=2 score_errors=1 max_abs=1.0; activated native=2 oracle=2 missing=0 extra=0 moved=2 score_errors=1 max_abs=0.9152999999999999; no_query_48=PASS
FAIL owned-filter [typed control]: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=3 oracle=2 missing=0 extra=1 moved=1 score_errors=1 max_abs=1.0; activated native=3 oracle=2 missing=0 extra=1 moved=1 score_errors=2 max_abs=0.7613; no_query_48=FAIL
  SAME-SCOPE direct native=3 oracle=2 missing=0 extra=1 moved=2 score_errors=0 max_abs=0.0; activated native=3 oracle=2 missing=0 extra=1 moved=2 score_errors=2 max_abs=0.23870000000000002
FAIL mutation injection: canonical_digest_changed=True native_exit=0 (snapshot probe; original callback API absent)
RESULT 4 PASS 17 FAIL 6 ERROR; 16 /26 no-query-48 matches; 0 fixtures meet SQL trigger/owner gate (not custody)
exit=1
```

### CLANG build (verbatim captured log)

```text
+ set -x
+ clang --version
+ head -1
clang version 17.0.0 (https://github.com/swiftlang/llvm-project.git 10999b6d034fe318f3d56c83bddb6572593a8bb0)
+ clang -std=c99 -O2 -Wall -Wextra -Werror -Wno-unused-function -pedantic -ffp-contract=off -fno-fast-math probe.c -lsqlite3 -lm -o probe-clang
```

### CLANG audit (verbatim captured log)

```text
Reference: /mnt/data/rt10-audit/oracle/source-runtime/doctor_lives/__init__.py
Native headers: 581af87ae480209b3fbff205d5452c51fbe1937c
Oracle: 73b4678924ba48ace79f59d3b55728012dd24528
Probe: /mnt/data/rt10-audit/probe-clang SQLite Python 3.46.1
PASS baseline: query='' limit=10000 sql_gate=0 digest=unchanged; direct native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=0 max_abs=0.0; activated native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=0 max_abs=0.0; no_query_48=PASS
FAIL canon-conflict: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=1 max_abs=1.0; activated native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=1 max_abs=0.9153; no_query_48=PASS
FAIL zero-accessibility: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=2 oracle=0 missing=0 extra=2 moved=0 score_errors=0 max_abs=None; activated native=2 oracle=0 missing=0 extra=2 moved=0 score_errors=0 max_abs=None; no_query_48=FAIL
  SAME-SCOPE direct native=2 oracle=0 missing=0 extra=2 moved=0 score_errors=0 max_abs=None; activated native=2 oracle=0 missing=0 extra=2 moved=0 score_errors=0 max_abs=None
PASS tie-break: query='' limit=10000 sql_gate=0 digest=unchanged; direct native=5 oracle=5 missing=0 extra=0 moved=0 score_errors=0 max_abs=0.0; activated native=5 oracle=5 missing=0 extra=0 moved=0 score_errors=0 max_abs=0.0; no_query_48=PASS
FAIL Unicode-query: query='I have this account in mind, without claiming I witnessed it: “KELVIN abcİ café”' limit=10000 sql_gate=0 digest=unchanged; direct native=5 oracle=5 missing=0 extra=0 moved=5 score_errors=2 max_abs=0.6666666666666665; activated native=5 oracle=5 missing=0 extra=0 moved=5 score_errors=2 max_abs=0.6666666666666665; no_query_48=PASS
FAIL owned-filter: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=3 oracle=0 missing=0 extra=3 moved=0 score_errors=0 max_abs=None; activated native=3 oracle=0 missing=0 extra=3 moved=0 score_errors=0 max_abs=None; no_query_48=FAIL
  SAME-SCOPE direct native=3 oracle=0 missing=0 extra=3 moved=0 score_errors=0 max_abs=None; activated native=3 oracle=0 missing=0 extra=3 moved=0 score_errors=0 max_abs=None
FAIL salience-pinned-rehearsal-open: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=3 oracle=3 missing=0 extra=0 moved=0 score_errors=3 max_abs=1.0000000000000002; activated native=3 oracle=3 missing=0 extra=0 moved=0 score_errors=3 max_abs=1.0000000000000002; no_query_48=PASS
FAIL signed-terminal-inhibition: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=4 oracle=4 missing=0 extra=0 moved=4 score_errors=1 max_abs=1.0; activated native=4 oracle=4 missing=0 extra=0 moved=2 score_errors=4 max_abs=1.03619; no_query_48=PASS
FAIL depth-two-best-and-cap: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=6 oracle=6 missing=0 extra=0 moved=6 score_errors=3 max_abs=1.0; activated native=6 oracle=6 missing=0 extra=0 moved=6 score_errors=6 max_abs=0.9561099999999999; no_query_48=PASS
FAIL dream-weighted-bonus: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=3 oracle=3 missing=0 extra=0 moved=0 score_errors=1 max_abs=1.0; activated native=3 oracle=3 missing=0 extra=0 moved=0 score_errors=3 max_abs=0.72; no_query_48=PASS
PASS no-query-top-three: query='' limit=10000 sql_gate=0 digest=unchanged; direct native=5 oracle=5 missing=0 extra=0 moved=0 score_errors=0 max_abs=0.0; activated native=5 oracle=5 missing=0 extra=0 moved=0 score_errors=0 max_abs=0.0; no_query_48=PASS
FAIL query-no-matching-seeds: query='nonexistent' limit=10000 sql_gate=0 digest=unchanged; direct native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=0 max_abs=0.0; activated native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=2 max_abs=0.15400000000000003; no_query_48=PASS
FAIL full-tag-and-NUL: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=4 oracle=4 missing=0 extra=0 moved=4 score_errors=2 max_abs=1.0; activated native=4 oracle=4 missing=0 extra=0 moved=4 score_errors=2 max_abs=1.0; no_query_48=PASS
FAIL inactive-transit-unowned: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=2 oracle=2 missing=0 extra=0 moved=2 score_errors=1 max_abs=1.0; activated native=2 oracle=2 missing=0 extra=0 moved=2 score_errors=1 max_abs=0.9153; no_query_48=PASS
FAIL negative-limit: query='' limit=-3 sql_gate=0 digest=unchanged; direct native=1 oracle=0 missing=0 extra=1 moved=0 score_errors=0 max_abs=None; activated native=1 oracle=0 missing=0 extra=1 moved=0 score_errors=0 max_abs=None; no_query_48=PASS
FAIL unbounded-1300-records: query='flask' limit=1300 sql_gate=0 digest=unchanged; direct native=48 oracle=1300 missing=1252 extra=0 moved=48 score_errors=0 max_abs=0.0; activated native=48 oracle=1300 missing=1252 extra=0 moved=48 score_errors=0 max_abs=0.0; no_query_48=PASS
FAIL large-tick-exact-age: query='' limit=10000 sql_gate=0 digest=unchanged; direct native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=2 max_abs=0.04857142857142849; activated native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=2 max_abs=0.04857142857142849; no_query_48=FAIL
  SAME-SCOPE direct native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=2 max_abs=0.04857142857142849; activated native=2 oracle=2 missing=0 extra=0 moved=0 score_errors=2 max_abs=0.04857142857142849
PASS empty: query='' limit=10000 sql_gate=0 digest=unchanged; direct native=0 oracle=0 missing=0 extra=0 moved=0 score_errors=0 max_abs=None; activated native=0 oracle=0 missing=0 extra=0 moved=0 score_errors=0 max_abs=None; no_query_48=PASS
ERROR developed-0: native exit=2 probe refused: not an error
ERROR developed-1: native exit=2 probe refused: not an error
ERROR developed-2: native exit=2 probe refused: not an error
ERROR developed-3: native exit=2 probe refused: not an error
ERROR developed-4: native exit=2 probe refused: not an error
ERROR developed-5: native exit=2 probe refused: not an error
FAIL zero-accessibility [typed control]: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=2 oracle=2 missing=0 extra=0 moved=2 score_errors=1 max_abs=1.0; activated native=2 oracle=2 missing=0 extra=0 moved=2 score_errors=1 max_abs=0.9152999999999999; no_query_48=PASS
FAIL owned-filter [typed control]: query='flask' limit=10000 sql_gate=0 digest=unchanged; direct native=3 oracle=2 missing=0 extra=1 moved=1 score_errors=1 max_abs=1.0; activated native=3 oracle=2 missing=0 extra=1 moved=1 score_errors=2 max_abs=0.7613; no_query_48=FAIL
  SAME-SCOPE direct native=3 oracle=2 missing=0 extra=1 moved=2 score_errors=0 max_abs=0.0; activated native=3 oracle=2 missing=0 extra=1 moved=2 score_errors=2 max_abs=0.23870000000000002
FAIL mutation injection: canonical_digest_changed=True native_exit=0 (snapshot probe; original callback API absent)
RESULT 4 PASS 17 FAIL 6 ERROR; 16 /26 no-query-48 matches; 0 fixtures meet SQL trigger/owner gate (not custody)
exit=1
```

### Pinned existing CI failure excerpts (timestamps omitted)

```text
Pinned GitHub Actions run 47008850249, commit 581af87ae480209b3fbff205d5452c51fbe1937c
GCC job 143921129045:
Traceback (most recent call last):
  File "/home/runner/work/The-Doctor-Lives/The-Doctor-Lives/research/minimus/runtime/test_rt_n09_bridge.py", line 200, in <module>
    run(a)
    ~~~^^^
  File "/home/runner/work/The-Doctor-Lives/The-Doctor-Lives/research/minimus/runtime/test_rt_n09_bridge.py", line 162, in run
    result=call('live-run',native,'life',start,4)
  File "/home/runner/work/The-Doctor-Lives/The-Doctor-Lives/research/minimus/runtime/test_rt_n09_bridge.py", line 33, in call
    assert p.returncode==code,(args,p.returncode,p.stderr.decode(errors='replace'))
           ^^^^^^^^^^^^^^^^^^
AssertionError: (('live-run', PosixPath('/home/runner/work/The-Doctor-Lives/The-Doctor-Lives/research/minimus/runtime/build/rt-n09-bridge-results/mixed-run.sqlite3'), 'life', 9, 4), 2, 'native lifecycle rejected or commit uncertain; inspect/retry exact request\n')
##[error]Process completed with exit code 1.
Clang job 143921129517:
Traceback (most recent call last):
  File "/home/runner/work/The-Doctor-Lives/The-Doctor-Lives/research/minimus/runtime/test_rt_n09_bridge.py", line 200, in <module>
    run(a)
    ~~~^^^
  File "/home/runner/work/The-Doctor-Lives/The-Doctor-Lives/research/minimus/runtime/test_rt_n09_bridge.py", line 162, in run
    result=call('live-run',native,'life',start,4)
  File "/home/runner/work/The-Doctor-Lives/The-Doctor-Lives/research/minimus/runtime/test_rt_n09_bridge.py", line 33, in call
    assert p.returncode==code,(args,p.returncode,p.stderr.decode(errors='replace'))
           ^^^^^^^^^^^^^^^^^^
AssertionError: (('live-run', PosixPath('/home/runner/work/The-Doctor-Lives/The-Doctor-Lives/research/minimus/runtime/build/rt-n09-bridge-results/mixed-run.sqlite3'), 'life', 9, 4), 2, 'native lifecycle rejected or commit uncertain; inspect/retry exact request\n')
##[error]Process completed with exit code 1.
```

---

## Historical evidence retained from the earlier scoped RT-N10 qualification

The following pre-existing evidence concerns the earlier tested commit 16dda790 and five-case laboratory harness, not the pinned 27-case audit above. Its successful scope is retained without promoting the later audit result.

# RT-N10 selection evidence (AS-004)

## Reference and scope

Tested implementation: [16dda790](https://github.com/Azimn/The-Doctor-Lives/commit/16dda790d4d6e22bebb0bf3ac7da66408d9b4b7d). The existing native `policy-bridge` is a read-only deliberation selection participant, not complete autonomous Noesis. It uses the existing recurrent readout, canonical conflict exclusion, dream accessibility, signed associative spreading, owned laboratory Telos intentions, policy-ranked candidates and selected memory IDs. Tower motor and prospective intention origins still fail closed. No thought admission, rehearsal, motor effect or retrieval audit is written by this command. The scratch relations are connection-local and introduce no persistent authority.

The pinned original oracle and comparisons are in [the tested harness](https://github.com/Azimn/The-Doctor-Lives/blob/16dda790/research/minimus/runtime/test_rt_n09_bridge.py). The bridge report labels its scope `no_query_policy_scoring_direct_retrieval_only`; that historical label is narrower than the exercised post-spreading retrieval and selection assertions. The successful jobs run the original scoring and retrieval functions, including the controlled signed owned graph, and compare ordered direct/post-spreading results, activation IDs, owned intentions, policy candidates and selected memories. Cases are due, concern, both, empty and owned-graph. Cartridge byte/logical immutability and deterministic replay, original neural-tick stability, quiet-trigger refusal and custody-tamper refusal are included.

## Observed qualification

[RT-N03 run 47007643965](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47007643965) completed successfully. Values below are independently transcribed from the bridge summary printed by each linked job. The report is retained as `build/rt-n09-bridge-results/report.json` in the corresponding CI artifact; artifact contents were not independently downloaded for this record.

| Metric | [GCC job 143916955966](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47007643965/job/143916955966) | [Clang job 143916956371](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47007643965/job/143916956371) |
|---|---:|---:|
| Matched pairs | 5 | 5 |
| Named checks | 38 | 38 |
| Maximum absolute base-action-score error | 4.223190214203143e-09 | 4.06335190494822e-09 |
| Maximum absolute adjusted-action-score error | 4.131007383390006e-09 | 3.9746579916233316e-09 |
| Maximum absolute state-pressure error | 4.223190214203143e-09 | 4.06335190494822e-09 |
| Peak RSS (KiB) | 9096 | 8920 |
| Lifecycle executable (bytes) | 329024 | 305360 |

The [brain-tests run 47007644043, job 143916957203](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47007644043/job/143916957203) also succeeded, with optional-dependency skips as recorded in its log. These resource measurements are for the scoped bridge subprocess and combined executable, not the complete individual. No formal milestone promotion.

## Reproduction

After the original founder generation, run the same pinned differential from the runtime directory with each compiler:

```sh
python test_rt_n09_bridge.py --root "$RUNNER_TEMP/original" --exe build/minimus-lifecycle --rt06 build/rt-n06-results --out build/rt-n09-bridge-results
```


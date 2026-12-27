# Certified RT-N10 ownership and graph retrieval follow-up (AS-004)

## Disagreements first

The unchanged 27-fixture inventory, using its original queries and limits, produced 8 PASS, 19 FAIL, 0 ERROR on both compilers (one PASS is a mutation control). The original audit produced 4 PASS, 17 FAIL, 6 ERROR. The formerly refused six historical developed copies now return results. All 26 retrieval cases match when the original itself is called with query=None and limit=48, including exact owned ID sets and both ordered ID/score arrays. With six additional retrieval controls the result is 32/32, maximum absolute error 0.0 across nonempty compared sets. No arbitrary query or limit support is claimed. The original queries and limits remain in the report.

Remaining original-scope failures: canon-conflict, Unicode-query, salience-pinned-rehearsal-open, signed-terminal-inhibition, depth-two-best-and-cap, dream-weighted-bonus, query-no-matching-seeds, full-tag-and-NUL, inactive-transit-unowned, negative-limit, unbounded-1300-records, developed-0 through developed-5, and both typed controls (query effects). The two untyped ownership controls and original large-tick fixture now match even under original fixture parameters.

## Source and implementation

Base 587ae62d1292d0da8cd18588532b8c0da9e7fcce; implementation 746794f001bb87d0b45d51383cf8b3eae0c7dda0. Existing branch commits cc28cec4 and 3d8674fe already repair TEMP reset and integer tick differences, including overflow-safe subtraction, so Claude's overlapping older patch is not replayed. Certified reference 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0, same relevant source blobs as historical reference 73b4678924ba48ace79f59d3b55728012dd24528. Reuse audit_format, certified v2 matcher, co_memory_fingerprint, co_metadata_fingerprint and RT-N13 intention reacquisition. New owned_memory.h blob 1ae15a69dfb85e506e257f04006a9712cd2e9d75 and retrieval_scope.h blob eacd8a47f34bc9d7390a7ad5a72f838c1f42dd5c. One temporary owned relation and one allowed relation, no new persistence authority. The certified read-only command is `minimus-lifecycle policy-bridge FROZEN_DB --certified-retrieval`; it shares direct scoring and signed graph traversal with RT-N10, filters direct and graph membership before dream accessibility, and preserves inaccessible owned nodes as allowed transit. The default sealed reviewer-kit policy bridge intentionally retains its historical oracle semantics; certified ownership/state markers are refused by the mutating legacy lifecycle. No silent downgrade. Certified retrieval does not authorize thought/action or checkpoint admission.

## Actual compiler results

Local shared-function probe compiled using system PCRE2 (not a production dependency change), GCC Debian 14.2.0-19 and Clang 17.0.0. Reproduce with the supplied audit archive and recovered test_ranked_memory.py SHA256 73b0166d7d4e3c898091dd617ec81abced0fe4554710cb173ddaddbff76ab655, certified doctor_lives source and historical developed database (including its WAL; copy with SQLite backup). The probe does not run the full cartridge lifecycle. It shares the candidate ownership, age, retrieval SQL and graph functions, with separately compiled audit glue. The old callback mutation control is replaced by an explicitly identified external writer between retrieval and output; the original function itself is unchanged. Six developed copies have 33,31,32,32,32,31 results respectively at the supported scope. Both raw summaries, exit 1 intentionally due to original-scope failures:

```text
GCC:
RESULT 15 PASS 19 FAIL 0 ERROR; 32 /32 no-query-48 matches; 0 fixtures meet SQL trigger/owner gate (not custody)
Clang:
RESULT 15 PASS 19 FAIL 0 ERROR; 32 /32 no-query-48 matches; 0 fixtures meet SQL trigger/owner gate (not custody)
```

Both JSON reports SHA256 8f26a274baa8ec9a3fd5b7c0ef5fe6280360db63c269e4fbeefa87198f600d47. Full logs and arrays are in the accompanying downloadable audit archive, not the repository. Exact age at 2^60 and additional dream-anchor fixture passed. Altered developed text, source event, declared plane, canonical metadata and manifest all matched the real original surviving owned IDs and scores. Cold tampered history refused on both sides; warm Python cached instance did not refuse the earlier-entry edit when head unchanged. No equivalence claim for that warm-cache path. External writer changed digest; local probe returned 2 before emission. This is not the old callback API or a universal concurrent mutation proof.

## Integrated CI

[Run 47035584169](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47035584169) succeeded both compilers, including existing regression suites, pinned embedded matcher, certified history and memory fingerprints. [GCC job 144010834301](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47035584169/job/144010834301), [Clang job 144010834703](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47035584169/job/144010834703). Brain-tests run 47035584183 succeeded. Exact raw certified test output is identical in both integration logs:

```json
{"case": "unbound", "owned": 0, "direct": 3, "activated": 3, "max_error": 0.0}
{"case": "declarations-only", "owned": 0, "direct": 0, "activated": 0, "max_error": 0.0}
{"case": "owned-transit", "owned": 2, "direct": 2, "activated": 2, "max_error": 0.0}
{"case": "inaccessible-owned-transit", "owned": 3, "direct": 2, "activated": 2, "max_error": 0.0}
{"case": "large-tick-dream", "owned": 3, "direct": 3, "activated": 3, "max_error": 0.0}
{"case": "tamper-text", "owned": 1, "direct": 1, "activated": 1, "max_error": 0.0}
{"case": "tamper-event", "owned": 1, "direct": 1, "activated": 1, "max_error": 0.0}
{"case": "tamper-plane", "owned": 1, "direct": 1, "activated": 1, "max_error": 0.0}
PASS cold history refusal
{"matched_pairs": 8, "cold_history_refused": true, "max_error": 0.0, "scope": "certified_no_query_48_only"}
```

Existing deliberation 112 checks and sensory 104 checks per compiler pass. CI 8 new retrieval pairs and refusal control are synthetic certified fixtures in the real common binary; historical 27-fixture local component audit is not an end-to-end cartridge run. Reproduction in runtime directory after building: `python test_rt_n10_certified.py --root "$RUNNER_TEMP/certified-history" --exe build/minimus-lifecycle --out build/certified-retrieval-results`.

## Not done

Full contextual query retrieval and arbitrary limits; certified default sealed policy and waking integration; typed admission writers and checkpoint attachment; full 27 fixtures in a sealed common lifecycle; equivalence of warm Python cached history behavior; original in-process callback mutation API; generalized Telos reacquisition beyond implemented RT-N13 cases; whole-individual or milestone qualification. No changes to certified main, P99, ANIMUS or recurrent substrate. Earlier negative evidence retained.

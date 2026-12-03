# AS-004 certified history adoption: implementation record (2026-12-02)

Certified oracle: 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0.
Research baseline: fc8175d1c60be43703388bd047f39e4614dee356.
First implementation: 6c70c1d2bbcf004f5f1d21114117589b36ca327a.

The existing bounded native lexical matcher gains a distinct v2 form check using the certified source's quote exclusion, subject position, first-person search and explicitly granted diary form. Legacy form and renderer paths are preserved. The common lifecycle executable now has a strictly read-only certified-history-audit path using the existing canonical chain audit and the shared lexical matcher. It does not install a native checkpoint or open any waking mutation path. Existing boundary rejection of newer ownership remains in force.

Reproduce with the existing minimus-rt-n03 workflow under both GCC and Clang. The new tests compare the actual pinned certified form and verify_subject_history against the native matcher and common executable. Synthetic mixed legacy/v2 fixtures, including a deliberately unverified binding, exercise the envelope only. Quote-only, ungranted diary, third-person, wrong version, head, tail and altered record controls must reject. Every fixture checks source bytes unchanged. The existing regression oracle remains pinned separately; do not substitute it for certified comparison.

Results: implementation committed; workflow qualification pending at authoring time. Do not promote any milestone from this record alone. No measured resource result yet. The stricter native envelope expects original canonical field counts; arbitrary extra fields are not supported. Historical developed checkpoint copies, typed memory fingerprints, metadata fingerprints, exact eligible phase/source binding, ownership filtering and graph transit, new admission writers, cold continuation, Affectus/Conclave/Phantasmagorium lifecycle integration and full independent individual remain open. No claim of ownership, authenticated historical import, or full certified equivalence.

## Observed first implementation qualification

[Run 47033616263](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47033616263): both GCC job 144004254108 and Clang job 144004253766 completed successfully, including prior integrated regression suites. Both reported exactly:

`{"comparisons": 26016, "mismatches": [], "invalid_controls": 5, "scope": "form only; no ownership or admission authority"}`

GCC executable 353656 bytes; maximum mixed sensory/life RSS 12952 KiB; 1300-record retrieval 9208 KiB, .04 s. Clang executable 326240 bytes; mixed RSS 12868 KiB; 1300-record retrieval 9052 KiB, .04 s. These measurements cover the earlier native runtime with v2 matcher linked, not the certified history audit path or full individual.

[Run 47033796787](https://github.com/Azimn/The-Doctor-Lives/actions/runs/47033796787) Clang job 144004867830 compiled the new common executable, then the certified history setup failed before executing the comparison: `fatal: pathspec 'doctor_lives' did not match any files`; tar exited nonzero. The archive command was executed in the runtime subdirectory. Correct the command to use the repository root, preserving the pinned commit and every test criterion. No history qualification from that failed arm.

## Certified memory fingerprints

The existing state-digest SHA stream and binary64 round-trip decimal mechanism are reused with a separate compact UTF-8 JSON serialization domain. The actual certified memory field list is preserved; canonical metadata includes complete sorted classification and provenance rows or null. The common executable exposes a read-only diagnostic for one memory ID, with no memory store or authority of its own. The CI differential uses actual TowerIpseity._memory_fingerprint and _canonical_metadata_digest on the certified store schema, checks Unicode and binary64 edges, mutable lifecycle fields, altered memory text, altered metadata and missing memory refusal. No claim of complete ownership until exact eligible phase/source binding, declarations and canonical import grants are wired into retrieval and mutation transactions. Qualification pending at commit time.

## Qualification correction

Run 47033979868 was marked successful, but GCC raw log 144005461771 shows `AssertionError: ('empty', CompletedProcess(... returncode=0 ... history_entries=0 ...))`. The fixture opened the certified oracle with tuple rows rather than sqlite3.Row; _read expects row['value']. A broad exception handler incorrectly classified the resulting TypeError as a certified refusal. The shell's tee pipeline hid the nonzero Python exit, so the green workflow does NOT qualify the history audit. Correct the fixture row factory, treat only actual PermissionError as refusal, and enforce pipefail for all matcher/certified test pipelines. No successful history claim from this run; original form report was separately inspected and contained 26016 comparisons and zero disagreements. Preserve the original failed logs.

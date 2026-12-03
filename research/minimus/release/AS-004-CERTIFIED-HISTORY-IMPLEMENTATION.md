# AS-004 certified history adoption: implementation record (2026-12-02)

Certified oracle: 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0.
Research baseline: fc8175d1c60be43703388bd047f39e4614dee356.
First implementation: 6c70c1d2bbcf004f5f1d21114117589b36ca327a.

The existing bounded native lexical matcher gains a distinct v2 form check using the certified source's quote exclusion, subject position, first-person search and explicitly granted diary form. Legacy form and renderer paths are preserved. The common lifecycle executable now has a strictly read-only certified-history-audit path using the existing canonical chain audit and the shared lexical matcher. It does not install a native checkpoint or open any waking mutation path. Existing boundary rejection of newer ownership remains in force.

Reproduce with the existing minimus-rt-n03 workflow under both GCC and Clang. The new tests compare the actual pinned certified form and verify_subject_history against the native matcher and common executable. Synthetic mixed legacy/v2 fixtures, including a deliberately unverified binding, exercise the envelope only. Quote-only, ungranted diary, third-person, wrong version, head, tail and altered record controls must reject. Every fixture checks source bytes unchanged. The existing regression oracle remains pinned separately; do not substitute it for certified comparison.

Results: implementation committed; workflow qualification pending at authoring time. Do not promote any milestone from this record alone. No measured resource result yet. The stricter native envelope expects original canonical field counts; arbitrary extra fields are not supported. Historical developed checkpoint copies, typed memory fingerprints, metadata fingerprints, exact eligible phase/source binding, ownership filtering and graph transit, new admission writers, cold continuation, Affectus/Conclave/Phantasmagorium lifecycle integration and full independent individual remain open. No claim of ownership, authenticated historical import, or full certified equivalence.

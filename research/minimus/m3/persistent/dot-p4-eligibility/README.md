# P4 persisted eligibility audit (2026-12-19)

This is a read-only diagnostic on a completed Tower SQLite record, not a replacement for native P4 or the acceptance assertion. The campaign and both earlier gates are untouched.

Run:

    python3 research/minimus/m3/persistent/dot-p4-eligibility/audit.py /path/to/native.sqlite3
    python3 research/minimus/m3/persistent/dot-p4-eligibility/test_audit.py research/minimus/runtime/mnemosyne_reconstruction.h

The baseline is `928402db5d82acbffee7bfd51a0a4ab9ae14045c`. The test extracts and executes the exact SELECT in `mn_project` against SQLite with controlled ownership/admission tables. The report separates ranked from selected, and breaks persisted eligibility failures into timing, classification, exact event binding and first-four selection. A marker is reported separately: its presence does not verify the fingerprint. Run against a closed DB or its consistent snapshot. IDs and stages are emitted, not recollection text.

12 synthetic SQLite checks passed. One case demonstrates an eligible ranked record absent from selected. Another demonstrates that a structurally eligible selected record can still be rejected by per-turn scope. The persisted diagnostic cannot reconstruct temporary ownership or admission, prove protected binding or valid UTF-8/rendering, or show actual donor activation; do not equate “structurally_eligible” with P4 success. No authentic run or compiler pass was recorded here. Next use the audit on the next failed/captured campaign database and locate which boundary eliminates the older lived source.

Donor review: [RFC 439](https://www.rfc-editor.org/rfc/rfc439.html) shows topical recurrence without necessarily picking up the preceding turn. [ChatScript's MIT control example](https://raw.githubusercontent.com/ChatScript/ChatScript/master/RAWDATA/HARRY/simplecontrol.top) separates stages of response selection, and [ALICE's GPL `that.aiml`](https://raw.githubusercontent.com/drwallace/aiml-en-us-foundation-alice/master/that.aiml) illustrates why surrounding context is a condition, not proof of a match. No donor prose or implementation was imported into this diagnostic.

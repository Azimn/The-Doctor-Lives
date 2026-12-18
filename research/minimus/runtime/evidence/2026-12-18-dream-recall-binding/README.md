# Bind dream attention to the native recollection

Exact campaign source: `aa1f8339d64a3c0b9e55517e6b69698a2ed5d955`, retrieval header
`92e782772e5c882f219250f56441a4547f80263b` and native renderer
`1d9171a33cced81b16b9b4cafde35c848411148b`.

The native renderer retains at most 700 Unicode code points. The
association SQL compared against the original report without truncating.
A genuine 701-code-point rendering therefore received no bonus; a
non-native, incorrectly untruncated record received one in its place.
The fix binds to the renderer's actual prefix, requires nonempty JSON
text, and leaves ownership, source lineage, protected cue, age and
weighting conditions unchanged.

Eleven matched SQLite fixture replays linked the actual C99 renderer and
executed the exact before/after SQL. At age zero the long native recall
went from 0 to .10 bonus, the false exact-full-text match from .10 to 0.
A byte-distinct prefix, protected cue, age-24 recall, mismatched cue
lineage, numeric report and empty report received no bonus in the patched
arm. Ordinary and exactly-700-character reports stayed unchanged. Memory
rows and journal count stayed unchanged. At age 23 the long recall gained
only the previously defined decayed amount, approximately .004167.

The 701-code-point case deliberately tests the renderer contract.
Current compact-generated reports may never hit that boundary. No new
autonomous dream, full certified transaction, or winner/action change is
claimed. Not a fix for the separate full Tower P4 activation failure.
No production, release or campaign-branch change.

Header change is applied only on this isolated branch.
Copy the pinned and patched retrieval headers to old.h and new.h. Run:
`python replay.py old.h new.h /path/to/minimus/phantasmagorium/ph_recall_native.c`.
Requires SQLite with JSON and UPDATE FROM plus a C99 compiler.

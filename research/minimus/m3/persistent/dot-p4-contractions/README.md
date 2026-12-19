# P4 contraction boundary replay

At baseline `928402db5d82acbffee7bfd51a0a4ab9ae14045c`, the P4 host treats every ASCII or curly apostrophe as a quotation, collapsing multi-sentence lived details before MN-N02 can rank them. The isolated candidate distinguishes apostrophes surrounded by ASCII letters from quotation delimiters. Ambiguous marks still preserve the whole account. It makes no changes to P4 admission, selected slots, acquisition, Telos, or donor scoring.

The replay extracts the actual host splitter, overlap and trim functions with original UTF-8 helpers, and links the unmodified C99 MN-N02 donor. Preconditions are supplied as fixtures: this does not run Tower or authenticate any source. GCC strict C99/UBSan: 7/9 baseline and 9/9 candidate. The two changed cases are straight and curly contractions. Rain and telescope still outrank each other as cues change; straight single, curly single, double quotes and an ambiguous possessive still remain indivisible. No Clang available on this executor.

From repository root:

    git show 928402db5d82acbffee7bfd51a0a4ab9ae14045c:research/minimus/runtime/mnemosyne_reconstruction.h >/tmp/p4-original.h
    python3 research/minimus/m3/persistent/dot-p4-contractions/replay.py . /tmp/p4-original.h gcc
    python3 research/minimus/m3/persistent/dot-p4-contractions/replay.py . research/minimus/runtime/mnemosyne_reconstruction.h gcc

This can preserve cue specificity **after** the policy selected a valid lived source. It does not explain why the natural acceptance run selected only reconstructed preawakening material or demonstrate an authentic selected P4 reconstruction. Use the previous persisted eligibility audit upstream first. Neither P4 release gate passed in this replay.

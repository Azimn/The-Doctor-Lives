# P4 temporal recall selection boundary
2026-12-24. Diagnostic-only increment on isolated research commit 17b67365c05118a663707210fe0793ac447c4b07. No native runtime change or qualification threshold adjustment.

## Actual persisted history
Read the frozen synthetic 139-cycle natural Tower DB, using SQLite read-only mode; compare the exact policy and retrieval receipt IDs, tick, decision-text SHA-256, candidate order, selected slots, and P4 source. The source database SHA-256 stayed 8066862182720d1e5fcd068c9a5d8ed2da6966c56bc93a0c7801f1fdb1da599a. The audit does not use present-day rehearsal or salience to reconstruct historical rankings.

Across the 104 later P4 decisions, 69 contained at least one of the seven previously temporally rendered roots. These are 130 root occurrences, not 130 independent episodes. None were ranked in the first four before or after spreading; only six reached the first eight (best rank five, median 33). All 130 had the same direct and post-spreading ordinal rank. 127 had a positive persisted episode-context score; this is lexical-context evidence, not verified reason to recollect the episode. None reached the selected set. The actual selected order diverged from the top four candidate order in 56/104 decisions, so the final selector is not universally ignoring reordering.

This narrows the problem: roots already sit low in the contextual ranking; the final four-slot pass cannot be blamed solely. Positive context pressure did not put any of these roots in the initial top four. The stored history does not capture final per-candidate numeric scores, historical query-hit counts, or complete contextual uniqueness. Do not give the roots arbitrary priority for passing P6D. In a future prospective natural life run, capture bounded actual ranking inputs and final contributions at the point of selection (on a disposable branch/store). That can distinguish ambiguous contextual terms, rehearsal, salience and downstream action cues.

## Native controls
Four actual calls to rt10_selection with identical supplied rank scores (not acquired-history inference) expose the final action-cue boundary: fifth-place candidate stays out without a cue, enters when an explore-specific cue is present, stays out for a different selected action with the identical text, and stays out for a near-match non-token. No altered motor action or historical score was asserted; these are deliberately controlled selector inputs. Seven verifier controls reject wrong tick, query digest, missing audit, reordered list, out-of-scope selected source and incorrect P4 binding; valid rank-five reranking passes. Raw native selector outputs and per-root historical rank receipts included; full historical order audit retained privately. No natural behavior improvement, P6D success or promotion claimed.

## Reproduce
From runtime:
```sh
D=evidence/2026-12-24-p4-selection-boundary
U=$(sed -n 's/^LIFECYCLE_UNITS = lifecycle.c //p' Makefile)
gcc -std=c99 -O2 -ffp-contract=off -fno-fast-math -DMINIMUS_RUNTIME_SHA256 -I. "$D/selector-control.c" $U -lsqlite3 -lpcre2-8 -lm -o /tmp/selector
/tmp/selector
python3 "$D/test-trace-selection.py"
python3 "$D/trace-selection.py" "$FROZEN_SYNTHETIC_139_DB"
make PCRE2_MODE=system mnemosyne-controls prospective-controls
```
The run used SQLite 3.46.1 with the official 3.55 header (zip SHA256 c3408626159420e3096ff78825648787eb92e3e1250ecbae1ea096cfeb1fd782). No canonical data is required or published.

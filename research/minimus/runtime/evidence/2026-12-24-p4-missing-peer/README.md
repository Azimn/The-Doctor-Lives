# P4 context contrast: missing peer evidence
2026-12-24, isolated research increment on bcb38f736aaf20fbaad951dabd93798b9976c672.

## Defect and change
The contrast guard silently discarded an otherwise eligible same-action peer if its immediate preceding observation was outside the allowed or owned scope. This made the remaining evidence appear uniquely identifying. Keep the peer via a LEFT JOIN; a null predecessor cannot establish uniqueness. No substitute older observation is read. Admission of the action, exact recording-beat overlap, immutable source identity and unguarded behavior remain unchanged. The guard is still explicitly opt-in.

## Executed native comparison
The fixture uses existing production acquisition and ownership helpers and three same-action episodes. One peer has identical preceding context; the other has distinctive context. Only temporary scope tables are lesioned; the serialized main databases are byte-identical. Full and partial cue tests use the actual native P4 candidate and donor reconstruction. Both before and after builds ran the identical fixture on SQLite 3.46.1.

| Case | guard before overlap | guard after overlap |
|---|---:|---:|
| complete ambiguous context | 0 | 0 |
| complete partial context | 0 | 0 |
| peer predecessor excluded, full cue | 1 | 0 |
| peer predecessor excluded, partial cue | .5 | 0 |
| peer predecessor unowned | 1 | 0 |
| peer action itself excluded, full cue | 1 | 1 |
| peer action itself excluded, partial cue | .5 | .5 |
| exact recording beat | 1 | 1 |

3/3 false contextual boosts withheld, 13/13 paired receipts unchanged, all non-temporal content and provenance intact (including unchanged flag-off receipts). A missing peer predecessor is uncertainty, not proof of a different episode. An excluded peer action is outside the operative comparison set. See raw controlled before/after logs and verifier.

## Real synthetic history and next seam
Independently reran both flag settings of the earlier 1,812-comparison native partial-context experiment over the unchanged frozen 133-cycle synthetic DB. Both outputs were byte-identical to the verified preceding public-source build. 802 native Mnemosyne and 76 prospective regression checks passed. Unchanged donors passed 512 reconstruction episodes (5,630 details) and 50,402 P6 arithmetic comparisons plus malformed controls against pinned main sources.

A separate read-only audit of the 139-cycle naturally selected Tower history finds seven temporal roots in 13 persisted episode receipts, last at policy tick 69. Of the 104 later persisted P4 decisions, 69 contained one or more of those roots in the recorded candidate pool, zero selected any of them, zero rendered them. Thus these already-acquired temporal episodes stopped reaching actual selected recall even though many continued appearing among candidates. This is evidence of a shortlist-to-selection bottleneck in this trajectory, not proof that selecting those roots would be appropriate, nor that generalization would follow. The next experiment should inspect actual cue relevance and ranking at that boundary without promoting roots merely to satisfy the gate. No P6D qualification, natural behavior improvement, production promotion or human evaluation claimed.

## Reproduce
From runtime:
```sh
D=evidence/2026-12-24-p4-missing-peer
U=$(sed -n 's/^LIFECYCLE_UNITS = lifecycle.c //p' Makefile)
gcc -std=c99 -O2 -ffp-contract=off -fno-fast-math -DMINIMUS_RUNTIME_SHA256 -I. "$D/scope-audit.c" $U -lsqlite3 -lpcre2-8 -lm -o /tmp/scope-audit
/tmp/scope-audit > /tmp/after.log
python3 "$D/verify-scope.py" "$D/before.log" /tmp/after.log
make PCRE2_MODE=system mnemosyne-controls prospective-controls
python3 "$D/trace-stage.py" "$FROZEN_SYNTHETIC_139_DB"
```
In this run the official 3.55 header (amalgamation zip SHA256 c3408626159420e3096ff78825648787eb92e3e1250ecbae1ea096cfeb1fd782) was paired with system SQLite 3.46.1. Raw natural history is retained privately, not the public tree. Do not run against canonical data. Existing active MINIMUS and production branches remain unchanged.

# P4 context contrast: incomplete observation cues
2026-12-24. Qualification extension, no runtime changes. Parent 28e58a6ce646c7fb7269874eaf23fad478c45aad.

The prior full-observation audit did not establish the tradeoff on incomplete context. Using the same frozen synthetic 133-cycle native history, this audit enumerates each proper contiguous sentence excerpt from source-verified preceding same-action observations, and invokes the native P4 candidate function read-only. Seven persisted temporal-reconstruction roots and 1,812 excerpt comparisons were processed per flag setting. The only toggled flag is PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4_CONTEXT_CONTRAST. Episode scope is enabled in both arms.

| Excerpt source | comparisons | overlap boosts disabled | overlap boosts enabled |
|---|---:|---:|---:|
| Root's own preceding context | 113 | 47 | 14 |
| Other same-action preceding contexts | 1699 | 196 | 0 |

The verifier confirms the source digest is unchanged, all candidate identity/lineage/text and non-temporal metrics are invariant, and all 33 lost own-context boosts have equally matching distinct peer contexts. Thus the optional guard trades ambiguous evidence for lower false contextual reinforcement; these are correlated deterministic excerpt comparisons, not independent behavioral trials. This is not evidence of autonomous recall, P6D completion, human semantic comprehension, or improved conversation. An independently compiled copy of the public parent produced byte-identical raw outputs to the cumulative research source; hashes are in public-pairs.txt.

## Reproduction
Use the original synthetic 133-cycle database (SHA256 5cc94604ede8cb9f3990e63f1200ea5d40668106bae0700b351f5cbfd043eafb), never a live or canonical DB. Read-only audit opens a transaction and verifies state digest. From runtime directory:
```sh
D=evidence/2026-12-24-p4-partial-context
U=$(sed -n 's/^LIFECYCLE_UNITS = lifecycle.c //p' Makefile)
gcc -std=c99 -O2 -ffp-contract=off -fno-fast-math -DMINIMUS_RUNTIME_SHA256 -I. "$D/partial-audit.c" $U -lsqlite3 -lpcre2-8 -lm -o /tmp/partial-audit
# Native SQLite 3.46.1 linked with the 3.55.0 header in this run.
# Same environment as 2026-12-24 full-context audit; P4, P5, P6, EPISODE_CONTEXT and EPISODE_SCOPE enabled.
PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4_CONTEXT_CONTRAST=0 /tmp/partial-audit "$DB" > "$D/partial-off.jsonl"
PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4_CONTEXT_CONTRAST=1 /tmp/partial-audit "$DB" > "$D/partial-on.jsonl"
python3 "$D/verify-partials.py"
```
Raw receipts are retained in the private experiment archive, not added to the public branch. Production and active MINIMUS remain unchanged.

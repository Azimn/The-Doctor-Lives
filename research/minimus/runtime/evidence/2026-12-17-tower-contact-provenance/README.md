# Preserve a silent encounter without remembering speech

The preceding `3c54317f` experiment withheld redundant lines, but the pinned
world's completion receipt still said “I exchanged a few words with Rosa
Brandl.” That stock sentence entered the owned history exactly as written.
A later turn could recall a conversation that the written sink never delivered.

For a completed `converse` with an already sealed native withholding decision
and no emission for that policy, admit “I encountered Rosa Brandl without
speaking.” This runs only after verification of the original receipt bytes.
Its exact provider wording, event identity and original source hash remain
available in a separate provenance record linked to the lived memory. The
provider, source signature, physical outcome status, first delivered opener
and failure paths are unchanged. An unexpected receipt body on this narrow
pinned path is not silently paraphrased.

## Reproduction

Use the unchanged providers pinned in
`../2026-12-17-tower-withhold-repeat/README.md` and a fresh native checkout:

```sh
PYTHONPATH=/path/to/reference/deps python test_autonomous_tower_life.py \
  --root /path/to/reference --tower /path/to/frozen-tower \
  --exe build/minimus-lifecycle --out /tmp/silent-contact \
  --prospective-life --cycles 16 > /tmp/contact.jsonl
python evidence/2026-12-17-tower-contact-provenance/compare_contact_projection.py \
  evidence/2026-12-17-tower-withhold-repeat/verified.json \
  /tmp/silent-contact/native.sqlite3 /tmp/contact.jsonl
```

The native run authenticates original physical receipts. The independent
comparison reopens the database and checks each of the seven contact policies
against the preceding branch's archived run, through physical status, written
sink, native acquisition event, lived memory and autobiographical history.

No visitor turn is generated or answered by this change. World-side scripted
visitor actions and its stock prose remain in the original provider. It is
not dialogue quality, exact original-engine parity, or a closed organ gate.

The first run completed all 16 world actions, then the independent appraisal
checker rejected the new text because it required exact provider wording for
every action. Both checkers now verify the same narrow source-bound exception
and keep exact equality everywhere else. The waking suite separately passed
554 checks with a local timer wrapper (no performance claim). The unchanged
appraisal arithmetic passed 1,500 donor comparisons, 15 focused reliability
and procedure controls, and 14 invalid-transition controls.

The fresh rerun matched all 16 action choices, the one acknowledged opening,
and the six withheld lines. Five completed silent contacts now have the
neutral lived account and exact linked provider provenance. The sixth silent
attempt ended in the same failed-contact outcome as before. All 16 cold
reservation replays and 73 actual appraisal comparisons passed.

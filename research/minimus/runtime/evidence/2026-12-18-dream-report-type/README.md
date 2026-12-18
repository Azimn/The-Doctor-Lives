# Dream recollection: require an actual report string

Campaign head: `aa1f8339d64a3c0b9e55517e6b69698a2ed5d955`; original header blob b99f9fd37b242889d6621d80055598ba6f1bb356;
native recall renderer blob 1d9171a33cced81b16b9b4cafde35c848411148b.

A compact sleep-journal entry's report was read as a C string without a
JSON type check. SQLite coerces numeric, boolean and container JSON values
to strings. In the extracted native candidate path, these values and the
empty string rendered as first-person recollections. This test does not
show malformed records in a real cartridge or explain the natural-run
P4/Telos regressions tracked separately in the integration register.

The candidate checks JSON type, nonempty text, and agreement between C
string and SQLite-reported byte lengths before the existing recall
candidate is copied. It fails closed instead of silently rewriting a
journal entry. It does not change weighting, cue selection, RNG, the
original donor files, or admission authority.

Matched real SQLite query and exact native C99 recall renderer:
nine fixtures passed. Normal, Unicode and exact 700-code-point rendering
matched byte for byte. Five invalid shapes no longer produced a
recollection candidate and left the output buffer unchanged. JSON null
was rejected in both conditions. The harness executes extracted code
with fixture journal rows; it does not run the full sleeping Tower
transaction, does not establish that rollback works in the host, and does
not certify raw JSON handling for all embedded-NUL encodings.

Applied only on this isolated branch.
`git apply --check` and the clean apply were verified locally against
the pinned header. To reproduce, use pristine and patched copies as
`old.h` and `new.h`, then run:
```sh
python probe.py old.h new.h /path/to/minimus/phantasmagorium/ph_recall_native.c
```
Requires a Linux C99 toolchain and installed libsqlite3.so.0.
Next: full authenticated matched sleep with a valid prior journal,
then a disposable corrupt-row cartridge with exact protected-state
rollback and no invented factual memory. No changes to campaign or release.

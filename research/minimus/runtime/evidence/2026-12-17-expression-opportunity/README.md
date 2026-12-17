# Actor-specific native Expression opportunity inspection

Base: `bb4b26478dffe2315700f91f9ec1762f3bfc06ce` (MINIMUS campaign). This changes no dialogue dependency, state admission path, or default behavior.

```sh
build/minimus-lifecycle certified-expression-opportunity CARTRIDGE.sqlite3 "Rosa Brandl"
```

This enters the native lifecycle through its ordinary certified boundary, current-state check and cartridge custody verification. It returns only the requested exact actor's unresolved direct question spans, source, trace IDs, tick and existing Noesis flag. It reads from the same event, memory, segmentation, thought and policy records that produced the pending opportunity. It returns null when there is no unresolved record and refuses an inconsistent or ambiguous result rather than choosing one. It does not mark an opportunity read or answered, interpret its premise as true, disclose surrounding testimony in the payload, or grant speech or delivery authority. Both `consider_reply` and `defer` remain visible as the existing Noesis decisions, not new permission.

Run the existing native acceptance suite with the pinned 1.0 founder `5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0`, native normal and fault-test binaries, plus the original Python dependencies. From the runtime directory:

```sh
python test_certified_waking.py --root /path/to/pinned-original --exe build/minimus-lifecycle \
  --fault build/minimus-lifecycle-fault --out /path/to/new-output-folder
```

The new assertions use the fixture's normal signed auditory ingress and cold CLI processes, not hand-written database rows. Check that Rosa’s revised question is recovered verbatim, including the title punctuation, while Henry’s question remains separate. A quote in Rosa's input is not returned. Exact actor selection is deliberate: a different spelling is not silently guessed. The clean database must have identical bytes after each query. The scope is input selection, not a generated answer, voice fidelity, or delivered adaptive conversation. The next seam is supplying a verified actor and eligible response on the real Tower conversational path, then closing a question only against that reply’s acknowledged delivery.

Local verification: GCC 14.2.0 strict C99; 554 certified waking checks passed. Dialogue segmentation separately passed 29 structural cases and nine refusal controls. This host lacks GNU time, so the acceptance run used a scratch copy with only the timing subprocess replaced; no resource claims. Clang was unavailable. See `observed.json` for the actual traces. No model calls or network calls were made during the runtime tests.

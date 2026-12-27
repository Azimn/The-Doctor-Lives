# EX-N05: original journal differential and native Expression bridge

Status: implementation and scoped reference-journal qualification complete; whole-subject integration gate open. This is the transition binding for the existing AS-004 lifecycle, not an extra executable, memory store, subject or clock. No production, ANIMUS or parallel psychology changes.

## Tested sources and boundaries

Exact local Git blob verification: speech_native.c 9d17226799af62f54b618f792d5a23236791802a, speech_delivery.h 6a2ba49c628ec7edeb72c7f436c0ce0837fe05b5, speech_delivery.c 68386facd89265ca2b557b9097db47c6ae672b1e, speech_self_hearing.h 1177b0672477560e8d587dd3f5948e59b834c860, speech_self_hearing.c b567074c94563230aeb2618ad1d9ec64e05886d2, self_hearing_adapter.py c8e65526af35efb24332a002c4e03935dd36a5c8. Original reviewer speech_emission.py blob 5de59a67172b9c5b3b1d09ad323f81a0ffcc89b2 at bc8f1e085a8604e4c65a24c96090aa4cd2513f62. New expression_adapter.py 99c48804a2b39d0ed0259533be837eb08b558998 and test_expression_adapter.py f1d8388486de8f07f5816e7babf19892e2814fa7.

The adapter substitutes the original journal's _row, prepare and emit_once using EX-N02/03/04 native functions. The original journal initializes and migrates schema in the research host. Existing prepared_text calls the substituted native read. The callback carries explicit UTF-8 byte spans, retains all attestation buffers through the C call, propagates sink exceptions after the C function returns, and reconstructs the original receipt object without dropping Unicode or embedded NULs. Only the existing sink provides actual delivery acknowledgment. No fallback after native rejection. installed(libpath) also composes the pinned EX-N04 subject-side corroboration context, retaining the original language gate and source admission authority. That composed context was not exercised in the actual full reviewer host in this run.

## Actual results

Linux x86-64, strict C99 GCC and Clang builds of exact speech_self_hearing.c translation unit. The exact original Python journal class runs as reference oracle, with fixed engineering timestamp injected and minimal engineer_time import stub in the local scratch package. The reference and native arms each perform seven distinct delivery cases, each with independent cold-process reopen. 14/14 matched pairs, 28 cold workers per compiler, 56 total accepted processes, repeated deterministic cases rather than independent psychological samples. ASCII, accented/CJK/emoji text, embedded NUL in key and payload, 4000 supplementary Unicode scalars, bad digest, lost ACK, wrong delivery key. Every initial case wrote the exact scratch-file output once (flush and fsync); no replay invoked sink. Four acknowledged cases returned matching receipt fields and exact SQL rows including non-ASCII sink ID; three uncertain cases retained emitting status and no receipt. Conflicting prepare rejected, identical prepare retained original ticks; no duplicate rows. Native self-hearing corroboration accepted exact acknowledged quotations only at matching ticks; wrong waking clock and all uncertain outcomes rejected. SQLite integrity passed for all worker inspections. Reference and native outcomes, rows and receipt values compared exactly. Both final reports byte-identical, SHA256 7fff48013609e056c126f584ccfe8911222590b2532ae83de36dfaf0f3a41c2b. Earlier combined compiler launch timed out during second compiler; complete Clang rerun on new scratch paths passed. A local transcription of the prior adapter had a mistaken source pin; corrected and verified exact Git blob before both final runs. No behavioral changes in reruns.

## Reproduction

From runtime directory, with the pinned original reviewer package available on PYTHONPATH (for journal-only reproduction, the exact speech_emission.py and its engineer_time import suffice; tests replace the timestamp):
```sh
gcc -std=c99 -O2 -Wall -Wextra -Werror -pedantic -shared -fPIC speech_self_hearing.c -lsqlite3 -lcrypto -o speech_gcc.so
clang -std=c99 -O2 -Wall -Wextra -Werror -pedantic -shared -fPIC speech_self_hearing.c -lsqlite3 -lcrypto -o speech_clang.so
python test_expression_adapter.py --lib speech_gcc.so --out NEW_GCC_TRIAL
python test_expression_adapter.py --lib speech_clang.so --out NEW_CLANG_TRIAL
```
Use fresh output directories, assertions enabled. Expected 14 matched pairs and 28 cold workers each.

## Remaining gate

The private full reviewer source kit, pinned dream donor and developed checkpoint were unavailable in the current workspace; direct repository clone was unavailable due to network/DNS restrictions. Do not claim actual local_turn execution, real first-person governor, autobiographical acquisition, neural consequences, or complete native Expression qualification from these journal tests. Next replace AS-002's ASCII-only _speech_patches with this installed context in a separate differential trial on immutable developed AS-003 copies; require actual self-hearing branch participation on an appropriate existing ownership-enabled checkpoint, exact original first-person history and source memory, neural checkpoint continuation, zero duplicate admissions and sink writes after restart, and no false admissions after uncertain delivery. Then bind the validated native Expression lifecycle into RT-N01/N02's existing executable, not a new runtime. Original full subject authority and verified persistence are still required. No release gates altered. Legacy hardware optional; portable C99 and minimal dependencies retained.

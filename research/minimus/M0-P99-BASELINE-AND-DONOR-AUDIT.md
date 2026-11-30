# P99 resource baseline and donor compatibility audit (M0, open)

Pinned P99 commit b4bc05fe32f9ae5b1fa23f106723d6eb6f55cde9, Git tree 71e4f91a60e8c02d26b0bf42f3bdc506babf689d, subtree PersonaConsole_v6. Source connector inspected 364 tracked blobs; exact Makefile and original tests/replay/micro_replay_test.js inspected. No P99 code modified. Current MINIMUS parent 6dec6b82f359f303b8726f1848a2d538f907613a already contains original Phantasmagorium substitution evidence. Do not rerun or claim new imagination results here.

## Baseline runner

p99_baseline.py verifies pinned tree, exports only the original donor subtree into a disposable directory, builds with the donor's unchanged Makefile, runs its original micro_replay_run and micro_size_report, and builds the original full template-capable host. Both host variants use the original three-chat, state and close sequence, seed 0x6060, pinned clock 1700000000000, template backend. New cartridge directory for each process, one warmup and five measured runs per profile. Require three replies, one state record, speech ledger and relationship trust, deterministic output within each profile. GNU time reports per-process peak RSS; elapsed time includes launch, I/O, startup and shutdown. Report executable and cartridge digests/sizes, generated mutable file sizes, per-run peak RSS and wall times. Do not claim that the full and Micro profiles provide identical features, or compare their three-chat elapsed time directly with MIN-001's 64 neural operations. No Windows package or long-run resource claim. AETHER and SLM are disabled in the original Micro target. Full template runtime can retain AETHER; do not remove it from MINIMUS simply to meet memory targets.

Run on Linux with an existing donor checkout, git, tar, GNU make/time, native C toolchain, Node for original build/test tools:
python research/minimus/min001/p99_baseline.py --checkout /path/to/Pretorius --report /path/outside/donor/p99-baseline.json

Validation in current execution environment: Python py_compile succeeded; parser accepted one synthetic valid response fixture and rejected four synthetic invalid cases (missing reply, missing state, insufficient speech entries, missing trust). Missing-checkout invocation produced blocked_or_failed report at verify_donor, no measurements. Actual build and host runs NOT performed. Direct git ls-remote fails Could not resolve host: github.com; pinned donor had no workflow runs returned by connector. Current workspace does not contain previous scratch source kit or donor checkout. 32-bit GCC probe with stdio.h, -m32 -march=pentium3 failed missing bits/libc-header-start.h. No Pentium III executable or runtime evidence. Linux x86_64 only. Local runner source blob 374987206c0f761a8cf5fdc199499d0f1ae6b186. No M2 advancement.

## Donor adoption boundaries, reviewed source

| P99 component | Verified source | Adoption constraint |
|---|---|---|
| Clock | core/engine_clock.c 3f289d37db5dba664e417ba6e9f488123a43209d | Override provides deterministic UTC, otherwise realtime wall clock. Use clock injection pattern, not wall time as lived time; preserve separate waking, recurrent and verified physical progression under single authority. |
| Memory firewall | memory/memory_firewall.c ddb0f069b58428bd51b204956ca6f07b605101c0 | Generic gate permits user input, system tick, cartridge load; episodic gate only permits user input. Renderer output rejected. Good direct-renderer isolation but insufficient for authenticated world acquisition and acknowledged self-expression. Do not relabel these as user input. Preserve typed source-specific Ipseity admission. |
| Open loops | memory/open_loops.c 5013ca0974c4297fd02e903c70e334b1ad6c4956 | Optional ring initializes defaults on missing/invalid sidecar. Canonical owned intentions cannot silently disappear on corruption or capacity eviction. Candidate compact cache only, with durable authority and explicit recovery. |
| Speech ledger | memory/speech_ledger.c 1b7da1cf8c1f4fdda6b29ae38c4065b74cd3e2fd | Optional bounded sidecar and default reset on malformed/incompatible version. Useful compact audit projection, not delivery acknowledgement authority; preserve original uncertain-delivery blocking. |
| AETHER | memory/aether.c 7bcf0f3ffe2a92f983f41ffb97e68e697db155d5 | Disk storage and fixed scratch put/query are promising candidates for bounded archive. Source review only: qualify retrieval equivalence, exact provenance, eviction/retention, consolidation, and crash recovery before adoption. |

These findings are not P99 runtime measurements or donor impairment tests. No donor mechanisms adopted here.

## Certified versus unified candidate

Fresh GitHub compare PR124 candidate e4b8db326fd45043951514f03c5b791c0f914e51 to certified 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0: certified is 12 commits ahead, none behind; 39 changed files, no neural.py change. Candidate differences include tower_ipseity.py (+485/-32), noesis_situated_choice.py (+280/-198), cognition.py (+209/-125), mnemosyne_pilot.py (+114/-72), first_person_governance.py (+68/-17), history.py (+69/-2), and new ownership/recovery tests. Do not adopt older owner, retrieval, policy, or admission paths as equivalent; actual function-level behavioral diff remains open. Continue from certified reference. M0 and MIN-001 remain open.

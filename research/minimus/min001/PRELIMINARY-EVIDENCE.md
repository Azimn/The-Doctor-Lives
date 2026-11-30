# MIN-001 Stage A preliminary smoke evidence

Status: **preliminary smoke PASS; certified oracle gate NOT RUN; MIN-001 remains OPEN.**

The native C source was transferred to an isolated Linux execution container. Its Git blob hash, 2c4a3d6f4d99652a26ab9609b9a560ce4e07885c, matches the committed file exactly. Compiler GCC 14.2.0, flags -std=c99 -O2 -ffp-contract=off -fno-fast-math -Wall -Wextra -Werror, linked libm. x86_64, Intel Xeon Platinum 8573C. Python NumPy 2.3.5, SciPy 1.17.0, OPENBLAS_NUM_THREADS=1. Direct Git checkout unavailable (container DNS cannot resolve GitHub); the local Python smoke oracle was a manual transcription of the pinned legacy founder generation, encoding, recurrence and reinforcement methods, NOT the verified full reference module. The committed replay.py retains the strict oracle hash gate and must be run in an actual checkout. No tolerance changes.

64 operations, 128 full state frames, 4096 neurons, 130595 recurrent edges, 41303 input edges. All tested elements met the preregistered numerical tolerance. All 128 substrate argmax comparisons matched; not a situated behavioral choice test. Native 31+33 restart produced byte-identical final snapshot. Truncation, out-of-range CSR, oversized edge count and nonfinite input were rejected (4/4). Unsupported configuration rejection remains to be run in the committed exact-oracle harness.

Max absolute errors (transcribed oracle only):

| Array | Error |
|---|---:|
| v | 4.76837158203125e-7 |
| rate | 8.940696716308594e-8 |
| bias | 0 |
| recurrent weights | 7.450580596923828e-9 |
| eligibility | 1.6763806343078613e-8 |
| motor weights | 7.450580596923828e-9 |
| motor bias | 1.4551915228366852e-10 |
| action probabilities | 5.228816113422852e-8 |

64-operation timing, 1 warmup discarded then 5 repetitions:

| Path | Median seconds | p95 seconds across runs |
|---|---:|---:|
| Native numerical CPU | .015454 | .0181242 |
| Native process wall incl. input/output checkpoint | .021493390 | .0245662382 |
| Transcribed Python numerical wall, pre-encoded inputs | .039323584 | .040912283 |

Native CPU samples: .014913, .018642, .014987, .016053, .015454. Native wall samples: .020783144, .025300501, .021476095, .021629187, .021493390. Python wall samples: .036863663, .040278005, .041070852, .039323584, .037466041. CPU and wall time are distinct metrics. Python timing excludes encoding and I/O; native wall includes process startup and binary checkpoint I/O. These are not certified comparative speedup results.

Executable 21024 bytes; static State struct 2156224 bytes; binary fixture 2147492 bytes. One separate /usr/bin/time native run reported peak RSS 2944 KiB, 64-step CPU time .014910 seconds. These are engine-only preliminary measurements, not full host deployment or distribution measurements. p95 per tick, long-run RSS and actual reference/P99 profiling remain unmeasured.

Attempted -m32 -march=pentium3 build failed because 32-bit libc development headers were absent (bits/libc-header-start.h). No legacy portability claim. Native text encoder and production checkpoint round-trip, RNG metadata migration, atomic persistence, developed/held-out fixtures, situated policy integration, complete M0 and P99 baselines remain open. Do not advance M2 or optimize the topology.

Local smoke source SHA-256 9fe7b3678c805ad53a78ca6cc231847daafd832d90bd189b47acfac266a7c721 (provided separately to owner). To execute the committed strict gate, run from the repository root: python research/minimus/min001/replay.py --output research/minimus/min001/local-result.json

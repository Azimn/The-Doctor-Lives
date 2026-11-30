# Host resource and portability evidence

Protocol frozen at 8702a4bae26a7eca33493e6112233b3f1847715b. GCC 14.2 Linux x86_64 Xeon Platinum 8573C; exact source blob a6c3125917062c07b923c17e27bc82cbaabbfaa5; native source blobs minimus.c 854ed6f2c7e3afbc61ecd1c38b91731876945a30, durable.h 2449b1d1c89bcd08f0ba22eccc713224a7f4dac6, encoder.c 4e1b180587513988fa0eb5f23ebd7a3e9d081cea. Instrumentation blobs resource_probe.c 66186cc9900f0c8bfad8d6068dda5ac528b2d7e4 and resource_probe.py 7f64d77052e76f496ecda908870fcc934a9183bb. One warmup, five measured processes per arm, same tick-96 starting state, same 64 text operations; 320 measured operations per arm. GNU time maximum resident set; CLOCK_MONOTONIC in C, perf_counter in Python. Native per-operation includes text record read, encoding, step and reinforcement. Python includes original diagnostics and stimulus construction; not kernel-equivalent. Process wall includes startup, checkpoint load and save, probe output and GNU time subprocess overhead. Native uses durable checkpoint, Python compressed NPZ; process wall is not like-for-like persistence format timing. Probe only accepts controlled scratch paths and must not be deployed as the operator.

| Metric | Python | Native |
|---|---:|---:|
| Median total operation wall (ms) | 63.819385 | 17.302215 |
| Pooled per-operation p95 (ms) | 4.974492 | 0.803249 |
| Median process wall (ms) | 1288.121709 | 45.027331 |
| Maximum observed peak RSS (KiB) | 112524 | 2944 |

Final state tick 160, dynamic arrays within frozen tolerance, argmax same; native metadata unchanged, lineage/static checks pass on return NPZ; each native repetition byte-identical and reference repetitions compare exactly for tested dynamic arrays. Max errors and individual runs in resource-exact.json. Native probe binary 31040 B; not the release replay executable. 97.38% lower measured RSS, 3.69x ratio of total operation times for this workload only. No whole-organism resource claim.

Alternate compiler: Clang 17.0.0 (10999b6d034fe318f3d56c83bddb6572593a8bb0) strict flags. replay.py, test_encoder.py, test_text_replay.py, test_migration.py and test_durable.py all exited successfully. Clang durable final envelope SHA256 9c23172dfdc19a6c0783b5acf05d575ade377c2453364d3fe051a555424c6b37 matches GCC B3 exactly. Clang executable 30864 B. ASan+UBSan compiler wrapper: clang -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer; ASAN_OPTIONS=detect_leaks=1, UBSAN_OPTIONS=halt_on_error=1. replay.py, test_text_replay.py, test_migration.py, test_durable.py completed successfully. No standalone ctypes encoder sanitizer run (instrumented shared library hosting requires separate setup); encoder exercised via text replay. These harnesses capture child stderr for expected rejection paths and check nonzero status; sanitizer result does not establish absence of diagnostics in those expected-failure children. Not a general memory-safety proof.

32-bit attempt: gcc -m32 -march=pentium3 -std=c99 -O2 -ffp-contract=off -fno-fast-math -Wall -Wextra -Werror minimus.c encoder.c -lm. Compiler failed in stdio.h and stdint.h: fatal error: bits/libc-header-start.h: No such file or directory. No multilib headers/runtime installed; no executable or 32-bit result. Actual Pentium III hardware not available. P99 donor baseline, historical checkpoint, full situated decisions and M0 remain open. No M2 advancement.

Reproduce host benchmark: OPENBLAS_NUM_THREADS=1 python research/minimus/min001/resource_probe.py

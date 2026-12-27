# MIN-001 B1 component evidence

Stage B1 component PASS on a byte-checked excerpt of the certified ExperienceEncoder and constants. Stage A exact full-module gate remains unexecuted. No integration, migration or Tower qualification claimed.

- C99 source Git blob: 4e1b180587513988fa0eb5f23ebd7a3e9d081cea. GCC 14.2.0, x86_64 Linux, -std=c99 -O2 -ffp-contract=off -fno-fast-math -Wall -Wextra -Werror.
- Python 3.13.5, NumPy 2.3.5, Unicode 15.1.0. Full Unicode scalar-to-ASCII lowercase check confirmed the two non-ASCII cases U+0130 and U+212A.
- 208/208 independent hashlib BLAKE2b-8 vectors, including block boundaries and seeded random inputs.
- 227 text fixtures x 11 action states = 2,497 encoder cases; 1,333,398 output values; max observed absolute error 0.0; exact scalar/action channels and zero/nonzero support.
- 10/10 malformed-input controls rejected; output unchanged. Valid empty input with NULL scalars passes.
- Excerpt: 1,832 bytes; FNV-1a64 075e7d156022caf5c; SHA-256 743f4110f436e6ddfdb793a6041bc0d2b3d59f8979551eb0a59325194a9dd498. Extracted from pinned neural.py, not independently reimplemented. The excerpt is preserved here only as test evidence; exact full-module execution is the default for test_encoder.py.
- Strict gate replay.py had an incorrect repository-root calculation (parents[2] was research/, not repository root); corrected to parents[3]. No tolerances or stimuli changed.
- Native encoder allocates a temporary buffer proportional to text bytes. This is not yet an end-to-end bounded-input deployment policy; no arbitrary truncation introduced. UTF-8 and finite-scalar validation explicitly reject malformed input. No full module or integrated text-to-recurrent test, peak encoder RSS, sanitizer or 32-bit result is claimed.

Run in checkout: python research/minimus/min001/test_encoder.py
Excerpt-only reproduction: python research/minimus/min001/test_encoder.py --excerpt research/minimus/min001/encoder-oracle-excerpt.txt
Run strict Stage A separately: python research/minimus/min001/replay.py --output research/minimus/min001/local-result.json

No M2 advancement. No production or ANIMUS modification.

# IC-002 reproduction

Use a disposable Linux work area, never a live brain state. Obtain the exact reviewer candidate-source directory and donor archive separately. The runner verifies both manifests and original Tower pin; not certified main. Requires Python 3.13 + reference dependencies, Node 22, GCC C99 and SQLite development headers with extension support. Assertions must be enabled.

From the MINIMUS checkout root, set ROOT to absolute candidate-source directory, ARCHIVE to absolute v0.5 archive, STAGE to a new scratch directory. Then:

```sh
mkdir "$STAGE"
M=research/minimus
cp "$M"/m3/persistent/{ic_integrated.py,ic_diagnostic.py,ic_donor.py,pf_extension.c,pf_telos.c} "$STAGE/"
cp "$M"/m3/{mn_reconstruct.c,mn_reconstruct_adapter.py,tl_completion.c,tl_completion_adapter.py} "$STAGE/"
cp "$M"/phantasmagorium/{ph_native.c,ph_fancy_native.c,ph_fancy_adapter.py} "$STAGE/"
cd "$STAGE"
for p in ph_native ph_fancy_native mn_reconstruct tl_completion; do
  gcc -std=c99 -O2 -Wall -Wextra -Werror -ffp-contract=off -fno-fast-math -shared -fPIC "$p.c" -lm -o "$p.so"
done
gcc -std=c99 -O2 -Wall -Wextra -Werror -shared -fPIC pf_extension.c -o pf_extension.so
OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 python ic_integrated.py --root "$ROOT" --archive "$ARCHIVE" --work "$STAGE/trial1" > trial1.log
OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0 python ic_diagnostic.py --root "$ROOT" --archive "$ARCHIVE" --work "$STAGE/control1" > control1.log
```

Inspect logs and raw JSONL; exact 24 autonomous / 5 controlled pairs with diff=[] and no FAILED lines required for the scoped result. A full autonomous continuity claim additionally requires ordered same-goal admission, distraction, sleep/dream, selected reconstruction, linked physical completion and restart boundaries, not merely matching arms. The recorded trial did NOT meet that conjunction. Never enable these research extensions on a public or production connection.

# MINIMUS native lifecycle research build (RT-N01/N02)

**Not the finished ten-organ engine.** This executable independently initializes a disposable cartridge from an authenticated, frozen reference database and migrated MINP0001 envelope, performs original bounded recurrent replay, executes the quiet one-tick original waking heartbeat, inspects and persists state, and exports the current neural envelope. It does not yet acquire new experiences, select recollection, dream, generate situated decisions or authorize motor effects. It refuses a heartbeat when the original would require unported deliberation. There is no renderer or network dependency in these paths. The existing all-ten hybrid assembly is retained as the behavioral comparison target.

## Build

A little-endian IEEE-754 host, C99 compiler, SQLite with JSON functions and development headers, standard C/math libraries, and make. Tested Linux x86-64 GCC 14.2 and Clang 17. POSIX exclusive initialization uses hard-link publication and directory fsync. Other systems are unqualified. Build from this directory:

```sh
make CC=gcc
```

Only the release binary is needed at runtime, with its linked native libraries. `make controls` additionally builds a fault-test binary and the previous native neural oracle; those are not release binaries.

## Native commands

The operator must provide a frozen, coherent, verified original DB and a corresponding MINP0001 neural envelope from the original checkpoint. Existing `min001/durable.py import` is the upstream offline NPZ migration tool (Python is needed for that migration, not for the native runtime). Prepare a single consistent snapshot of a closed original SQLite database, including WAL recovery if applicable. Never run this research executable on production state or operate the original host on the new native cartridge. The two source artifacts must belong to the same individual/checkpoint; this runner verifies structural integrity and envelope digest, not the full cross-artifact custody relationship.

```sh
./build/minimus-lifecycle init NEW.sqlite3 FROZEN.sqlite3 START.minp EXPECTED_SHA256
./build/minimus-lifecycle inspect NEW.sqlite3
./build/minimus-lifecycle heartbeat NEW.sqlite3 wake-001 PRIOR_WAKING_TICK
./build/minimus-lifecycle advance NEW.sqlite3 replay-001 PRIOR_NEURAL_TICK OPERATIONS.mint
./build/minimus-lifecycle export NEW.sqlite3 > RETURN.minp
```

The `advance` input is the existing MIN-001 `MINT0001` text operation format (engineering replay, not a user message or world receipt). The caller provides the prior canonical waking or neural tick from `inspect`, respectively. A request ID must be unique across both operations; repeat an identical ID, prior tick, and input only to recover its existing receipt. An existing target is never replaced by `init`. On an interrupted or uncertain publication, inspect the target; if missing, repeat initialization from the frozen inputs. The `attach` command initializes an explicitly disposable, already-copied original DB in place. Its syntax is `attach DB MINP EXPECTED_SHA256`. Do not supply a live original DB. A failed or interrupted initialization may leave an unreferenced `.minimus-init.*` staging file; remove it only after confirming no active process owns it. Export stdout contains binary MINP bytes, not JSON. Do not redirect to an existing valuable file.

## Evidence reproduction

Use original reviewer source kit and a separately preserved IP-N02 developed scratch state, not the enclosed archive as a data source. Assertions enabled; Python and its reference dependencies are offline test/oracle dependencies only. The evidence archive contains no cognitive database, original NPZ, operation stream, or donor content.

```sh
make CC=gcc all controls
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
python test_rt_n01.py --root KIT --state FROZEN_STATE_DIRECTORY --exe build/minimus-lifecycle --fault build/minimus-lifecycle-fault --legacy build/min001-oracle --out NEW_REPLAY_TRIAL
python test_rt_n02.py --root KIT --state FROZEN_STATE_DIRECTORY --fixture NEW_REPLAY_TRIAL --exe build/minimus-lifecycle --fault build/minimus-lifecycle-fault --out NEW_WAKING_TRIAL
python test_offline_linux.py --exe build/minimus-lifecycle --fixture NEW_REPLAY_TRIAL --out NEW_OFFLINE_TRIAL
```

The frozen state used for the published heartbeat harness has 33 entries, waking tick 9 and neural tick 8. The harness is deliberately pinned to that developed scenario. The offline test requires libseccomp on Linux; the deployed runtime does not. All output directories must be new. Repeat with `CC=clang BUILD_DIR=build-clang` and separate scratch paths. The test oracle builds the documented MINP format from the original loaded network, rather than executing the upstream migration command. It compares actual native output against both the unchanged MIN-001 CLI and the original Python neural oracle.

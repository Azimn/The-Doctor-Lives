"""07A native replay must stay inside the NPZ signed clock domain."""
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from migration import snapshot
from replay import PretoriusRecurrentSubstrate, export, fixture, source_check


def verify(exe, root):
    source_check()
    net = PretoriusRecurrentSubstrate()
    initial = root / "initial.bin"
    export(net, initial)
    raw = bytearray(initial.read_bytes())
    limit = (1 << 63) - 1
    failures = []
    for offset, count in ((-1, 1), (0, 0), (0, 1), (-1, 2), (1, 0)):
        struct.pack_into("<Q", raw, 16, limit + offset)
        initial.write_bytes(raw)
        ops = root / "ops"
        fixture(net, 0, count, ops)
        output = root / f"out-{offset}-{count}"
        trace = output.with_suffix(".trace")
        run = subprocess.run([exe, initial, ops, output, trace], capture_output=True)
        if initial.read_bytes() != raw:
            raise RuntimeError("source overwritten")
        valid = offset + count <= 0
        if valid:
            ok = run.returncode == 0 and snapshot(output.read_bytes())["tick"] == limit
        else:
            ok = run.returncode == 2 and not output.exists() and not trace.exists()
        print(offset, count, run.returncode, output.exists(), trace.exists(), ok)
        if not ok:
            failures.append((offset, count))
    if failures:
        raise SystemExit(f"clock boundary failures: {failures}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        verify(Path(sys.argv[1]).resolve(), Path(tmp))

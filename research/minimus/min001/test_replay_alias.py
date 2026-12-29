"""Check POSIX raw replay collisions with the certified substrate."""
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from replay import PretoriusRecurrentSubstrate, export, fixture, source_check


def run(exe):
    source_check()
    net = PretoriusRecurrentSubstrate()
    failed = []
    for case in ("clean", "reuse", "trace_input", "trace_ops", "trace_output",
                 "output_ops", "output_input", "hardlink", "symlink", "dangling"):
        with TemporaryDirectory() as directory:
            initial, ops, output, trace = (Path(directory) / name for name in
                                           ("initial", "ops", "output", "trace"))
            export(net, initial)
            fixture(net, 0, 1, ops)
            originals = initial.read_bytes(), ops.read_bytes()
            if case == "reuse":
                output.touch()
                trace.touch()
            elif case == "trace_input":
                trace = initial
            elif case == "trace_ops":
                trace = ops
            elif case == "trace_output":
                trace = output
            elif case == "output_ops":
                output = ops
            elif case == "output_input":
                output = initial
            elif case == "hardlink":
                trace.hardlink_to(initial)
            elif case == "symlink":
                output.symlink_to(ops)
            elif case == "dangling":
                trace.symlink_to(output)
            result = subprocess.run([exe, initial, ops, output, trace], capture_output=True)
            intact = originals == (initial.read_bytes(), ops.read_bytes())
            if case in ("clean", "reuse"):
                ok = (result.returncode == 0 and output.stat().st_size == len(originals[0])
                      and trace.stat().st_size > 0)
            else:
                ok = result.returncode == 2 and b"unsafe" in result.stderr
            print(case, result.returncode, "intact" if intact else "DAMAGED")
            if not (ok and intact):
                failed.append(case)
    if failed:
        raise SystemExit("failed: " + ", ".join(failed))


if __name__ == "__main__":
    run(sys.argv[1])

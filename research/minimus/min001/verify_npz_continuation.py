"""07A. Run with a compiled MIN-001 executable and the pinned oracle."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from migration import export_bundle, restore
from replay import PretoriusRecurrentSubstrate, advance, fixture, native, reader, source_check


def verify(exe, root):
    source_check()
    net = PretoriusRecurrentSubstrate()
    source = root / "founder.npz"
    net.save(source)
    bundle = root / "initial"
    export_bundle(source, bundle)
    initial = bundle / "initial.bin"
    fixture(net, 0, 64, root / "full")
    native(exe, initial, root / "full", root / "control")
    maxima = {}
    checkpoints = []
    for start, stop in ((0, 17), (17, 43), (43, 64)):
        fixture(net, start, stop, root / "ops")
        final = root / f"{stop}.bin"
        trace = root / f"{stop}.trace"
        native(exe, bundle / "initial.bin", root / "ops", final, trace)
        with trace.open("rb") as fp:
            compare = reader(fp, maxima)
            for i in range(start, stop):
                advance(net, i, compare)
            if fp.read(1):
                raise ValueError("trailing trace")
        returned = root / f"{stop}.npz"
        receipt = restore(source, bundle, final, returned)
        bundle = root / f"bundle-{stop}"
        export_bundle(returned, bundle)
        if receipt["tick"] != stop or (bundle / "initial.bin").read_bytes() != final.read_bytes():
            raise ValueError("checkpoint mismatch")
        checkpoints.append(stop)
        source = returned
    control = (root / "control").read_bytes()
    if control != final.read_bytes() or control == initial.read_bytes():
        raise ValueError("continuation mismatch or unchanged founder")
    return dict(checkpoints=checkpoints, oracle_stages=128, maxima=maxima,
                uninterrupted_equal=True, final_sha256=hashlib.sha256(control).hexdigest())


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("oracle requires assertions enabled")
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(verify(Path(sys.argv[1]).resolve(), Path(tmp)), indent=2))

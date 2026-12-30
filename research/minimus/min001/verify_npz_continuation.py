"""07A. Run with a compiled MIN-001 executable and the pinned oracle."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

from migration import export_bundle, restore
from replay import PretoriusRecurrentSubstrate, advance, fixture, native, reader, source_check


def verify(exe, root, checkpoint=None):
    source_check()
    source = root / "source.npz"
    if checkpoint is None:
        PretoriusRecurrentSubstrate().save(source)
    else:
        # Validate and replay a private copy of the same input bytes.
        source.write_bytes(checkpoint.read_bytes())
    bundle = root / "initial"
    origin = export_bundle(source, bundle)
    net = PretoriusRecurrentSubstrate.load(source)
    offset = int(net.tick)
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
        receipt = restore(source, bundle, final, returned,
                          replay_exe=exe, operations=root / "ops")
        if receipt["replayed_operations_sha256"] != hashlib.sha256((root / "ops").read_bytes()).hexdigest():
            raise ValueError("operation log mismatch")
        bundle = root / f"bundle-{stop}"
        export_bundle(returned, bundle)
        if receipt["tick"] != offset + stop or (bundle / "initial.bin").read_bytes() != final.read_bytes():
            raise ValueError("checkpoint mismatch")
        checkpoints.append(offset + stop)
        source = returned
    control = (root / "control").read_bytes()
    if control != final.read_bytes() or control == initial.read_bytes():
        raise ValueError("continuation mismatch or unchanged founder")
    return dict(source_sha256=origin["source_sha256"], initial_tick=offset,
                checkpoints=checkpoints, oracle_stages=128, maxima=maxima,
                uninterrupted_equal=True, final_sha256=hashlib.sha256(control).hexdigest())


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("oracle requires assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    parser.add_argument("--checkpoint", type=Path, help="Existing schema-1 NPZ, read only")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(verify(args.exe.resolve(), Path(tmp), args.checkpoint), indent=2))

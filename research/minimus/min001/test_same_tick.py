"""07A migration must reject state changes without clock progress."""
import struct
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from migration import export_bundle, restore
from replay import PretoriusRecurrentSubstrate, fixture, native


def verify(exe, root):
    source = root / "source.npz"
    net = PretoriusRecurrentSubstrate()
    net.save(source)
    bundle = root / "bundle"
    export_bundle(source, bundle)
    initial = bundle / "initial.bin"
    ops, final = root / "ops", root / "final"
    for count in (0, 1):
        ops.write_bytes(struct.pack("<I", 0))
        if count:
            fixture(net, 0, count, ops)
        native(exe, initial, ops, final)
        result = restore(source, bundle, final, root / f"valid{count}.npz")
        print("valid", count, result["tick"])
        if result["tick"] != net.tick + count:
            raise AssertionError("control tick mismatch")
    changed = bytearray(final.read_bytes())
    struct.pack_into("<Q", changed, 16, net.tick)
    if changed == initial.read_bytes():
        raise AssertionError("no dynamic change")
    final.write_bytes(changed)
    output = root / "invalid.npz"
    try:
        restore(source, bundle, final, output)
    except ValueError as error:
        if str(error) != "native state changed without tick advance" or output.exists():
            raise
        print("same tick change rejected before publication")
    else:
        raise SystemExit("same tick change accepted, published=" + str(output.exists()))


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        verify(Path(sys.argv[1]).resolve(), Path(directory))

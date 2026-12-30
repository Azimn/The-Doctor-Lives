"""07A. Compare two real one-step branches with identical clocks."""
import sys
import os
import hashlib
from unittest.mock import patch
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
    for i in (0, 1):
        ops = root / f"ops{i}"
        fixture(net, i, i + 1, ops)
        native(exe, bundle / "initial.bin", ops, root / f"state{i}")
    if (root / "state0").read_bytes() == (root / "state1").read_bytes():
        raise AssertionError("branches did not diverge")
    # A consumer may take the published checkpoint immediately.
    link = os.link
    collected = root / "collected.npz"
    def consume(src, dst):
        link(src, dst)
        dst.rename(collected)

    with patch("migration.os.link", side_effect=consume):
        receipt = restore(source, bundle, root / "state0", root / "handoff.npz",
                          replay_exe=exe, operations=root / "ops0")
    if receipt["returned_sha256"] != hashlib.sha256(collected.read_bytes()).hexdigest():
        raise AssertionError("receipt does not identify collected bytes")
    print("immediate pickup verified", receipt["tick"])

    rejected = 0
    for i in (0, 1):
        for j in (0, 1):
            output = root / f"return{i}{j}.npz"
            try:
                receipt = restore(source, bundle, root / f"state{i}", output,
                                  replay_exe=exe, operations=root / f"ops{j}")
            except ValueError as error:
                if i == j or str(error) != "operation replay mismatch" or output.exists():
                    raise
                rejected += 1
                print(i, j, "rejected before publication")
            else:
                print(i, j, "published", receipt["tick"])
                if receipt["tick"] != 1 or not output.exists():
                    raise AssertionError("invalid return")
    if rejected != 2:
        raise SystemExit("wrong branch accepted")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        verify(Path(sys.argv[1]).resolve(), Path(directory))

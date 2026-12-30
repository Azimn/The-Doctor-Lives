"""POSIX short-write regression. Run with the native replay executable."""
import zlib
import resource
import signal
import struct
import subprocess
import sys
import tempfile
from pathlib import Path


def limit():
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
    resource.setrlimit(resource.RLIMIT_FSIZE, (4096, 4096))


def checkpoint(tick):
    # 4096 rows, one stored entry in row zero of each CSR matrix.
    matrix = struct.pack("<4098I", 0, *([1] * 4096), 0)
    return (struct.pack("<8sIIQ", b"MINA0001", 1, 1, tick) + matrix * 2
            + bytes(4096 + 4 * (3 + 13 * 4096 + 10)))


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    src, ops, dst = (root / name for name in ("src", "ops", "dst"))
    src.write_bytes(checkpoint(37))
    ops.write_bytes(bytes(4))
    cmd = [sys.argv[1], src, ops, dst, "none"]
    failures = 0
    for existing in (False, True):
        dst.unlink(missing_ok=True)
        if existing:
            dst.write_bytes(checkpoint(12))
        rc = subprocess.run(cmd, preexec_fn=limit).returncode
        preserved = dst.read_bytes() == checkpoint(12) if existing else not dst.exists()
        clean = not list(root.glob("dst.minimus.*"))
        print(existing, rc, dst.stat().st_size if dst.exists() else None, preserved, clean)
        if rc != 2 or not preserved or not clean:
            failures += 1
        subprocess.run(cmd, check=True, capture_output=True)
        if dst.read_bytes() != checkpoint(37):
            raise SystemExit("retry mismatch")
    print("both retries byte identical")
    meta = bytearray(1584)
    meta[:40] = b"a6c3125917062c07b923c17e27bc82cbaabbfaa5"
    meta[120] = 1
    meta[144:] = struct.pack("<720H", *range(720))
    raw = checkpoint(37)
    body = struct.pack("<8sII", b"MINP0001", len(meta), len(raw)) + meta + raw
    src.write_bytes(body + struct.pack("<I", zlib.crc32(body)))
    dst.unlink()
    subprocess.run(cmd, check=True, capture_output=True)
    if dst.read_bytes() != src.read_bytes():
        raise SystemExit("durable envelope mismatch")
    print("durable envelope byte identical")
    sys.exit(failures)

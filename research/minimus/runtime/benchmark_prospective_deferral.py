"""Compare real native appraisal CPU time and exact audit parity."""
import argparse
import json
import os
from pathlib import Path
from statistics import median
import subprocess
from tempfile import TemporaryDirectory


def compare(baseline, candidate, sizes, repetitions):
    env = dict(os.environ, PRETORIUS_EXPERIMENTAL_PROSPECTIVE="1")
    with TemporaryDirectory(prefix="telos-deferral-") as tmp:
        for count in sizes:
            timings = {"baseline": [], "candidate": []}
            expected = None
            for rep in range(repetitions):
                arms = [("baseline", baseline), ("candidate", candidate)]
                if rep % 2:
                    arms.reverse()
                for name, executable in arms:
                    db = Path(tmp) / f"{count}-{rep}-{name}.db"
                    result = subprocess.run([str(executable.resolve()), str(db), str(count)],
                                            text=True, capture_output=True, env=env, timeout=240,
                                            check=True)
                    row = json.loads(result.stdout)
                    assert row["episodes"] == count and row["cpu_ms"] >= 0
                    row = row.pop("cpu_ms"), row["audit"]
                    if expected is None:
                        expected = row[1]
                    assert row[1] == expected, (count, rep, name, row[1], expected)
                    timings[name].append(row[0])
                    db.unlink()
            print(json.dumps({"episodes": count, "exact_audit_parity": True,
                              "timings_cpu_ms": timings,
                              "median_cpu_ms": {k: median(v) for k, v in timings.items()},
                              "audit": expected}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--sizes", type=int, nargs="+", default=[1, 16, 128, 512, 1024])
    parser.add_argument("--repetitions", type=int, default=3)
    args = parser.parse_args()
    if min(args.sizes) < 1 or max(args.sizes) > 4096 or not 1 <= args.repetitions <= 9:
        parser.error("sizes 1..4096 and repetitions 1..9 required")
    if len(set(args.sizes)) != len(args.sizes):
        parser.error("sizes must be distinct")
    compare(args.baseline, args.candidate, args.sizes, args.repetitions)

"""Run all native controls and compare outcomes to a reviewed baseline."""
import argparse
import concurrent.futures
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from run import CASES, HERE


def measure(case):
    try:
        proc = subprocess.run([sys.executable, str(HERE / "run.py"), case],
                              capture_output=True, text=True, timeout=120)
        if proc.returncode:
            raise ValueError(proc.stderr[-2000:])
        data = json.loads(proc.stdout)
        if data["case"] != case or not data["result"] or not data["sources"]:
            raise ValueError("invalid evidence")
        return data
    except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as exc:
        return {"error": str(exc)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=4)
    args = parser.parse_args()
    expected = json.loads(args.baseline.read_text())["results"] if args.baseline else {}
    if len(set(CASES)) != len(CASES):
        raise ValueError("duplicate case")
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        reports = dict(zip(CASES, pool.map(measure, CASES)))
    failures = {k: v["error"] for k, v in reports.items() if "error" in v}
    results = {k: v["result"] for k, v in reports.items() if k not in failures}
    sources = {}
    for report in reports.values():
        for path, digest in report.get("sources", {}).items():
            if sources.setdefault(path, digest) != digest:
                failures[path] = "source changed during run"
    for path, digest in sources.items():
        if hashlib.sha256((HERE.parent / path).read_bytes()).hexdigest() != digest:
            failures[path] = "source mismatch"
    drift = sorted(k for k in expected if results.get(k) != expected[k])
    compilers = sorted({v["compiler"] for v in reports.values() if "compiler" in v})
    print(json.dumps(dict(scope="isolated controls only", compilers=compilers,
                          results=results, failures=failures, drift=drift,
                          sources=sources), indent=2, sort_keys=True))
    return int(bool(failures or drift or len(compilers) != 1))


if __name__ == "__main__":
    sys.exit(main())

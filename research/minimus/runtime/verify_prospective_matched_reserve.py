"""Check an exact observed-state fork through both real lifecycle binaries."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
from tempfile import TemporaryDirectory


def verify(source, tower, baseline, candidate):
    host = Path(__file__).resolve().parent / "tower_provider/tower_lifecycle.js"
    env = dict(os.environ, PRETORIUS_EXPERIMENTAL_PROSPECTIVE="1")
    with TemporaryDirectory(prefix="telos-matched-") as tmp:
        def fork(parent, name):
            dest = Path(tmp) / name
            dest.mkdir()
            for name in ("native.sqlite3", "world.json", "world.json.snapshots", "world.json.events"):
                path = parent / name
                if path.is_dir():
                    shutil.copytree(path, dest / name)
                elif path.exists():
                    shutil.copyfile(path, dest / name)
            return dest

        def run(directory, executable, mode):
            out = subprocess.run(["node", str(host), str(tower.resolve()),
                                  str(directory / "world.json"), "minimus-autonomous-life",
                                  str(directory / "native.sqlite3"), str(executable.resolve()),
                                  str(source.resolve() / "source.key"), mode],
                                 capture_output=True, text=True, check=True, env=env, timeout=180)
            return json.loads(out.stdout)

        # Caller runs this after the provider harness has closed all writers.
        same = fork(source, "observed")
        observed = run(same, baseline, "observe")
        assert observed["observed_only"] and observed["pending"] is None
        trials = [fork(same, n) for n in ("baseline", "candidate")]
        assert (trials[0] / "native.sqlite3").read_bytes() == (trials[1] / "native.sqlite3").read_bytes()
        snapshot = hashlib.sha256((same / "native.sqlite3").read_bytes()).hexdigest()
        outputs = []
        for d, exe in zip(trials, (baseline, candidate)):
            result = run(d, exe, "reserve")
            assert result["reserved_only"] and not result["admitted"]
            with sqlite3.connect((d / "native.sqlite3").as_uri()+"?mode=ro", uri=True) as con:
                raw = con.execute("SELECT state_pressure_json FROM policy_decisions WHERE id=?",
                                  (result["pending"]["policy"],)).fetchone()[0]
            outputs.append((result["pending"], json.loads(raw)))
        assert outputs[0] == outputs[1], "Matched reserve differs"
        print(json.dumps(dict(matched_input_sha256=snapshot, exact_pending_and_full_policy=True,
                              physical_dispatch=False, action=outputs[0][0]["choice"],
                              audit=outputs[0][1]["prospective_goals"])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "tower", "baseline", "candidate"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    verify(args.source, args.tower, args.baseline, args.candidate)

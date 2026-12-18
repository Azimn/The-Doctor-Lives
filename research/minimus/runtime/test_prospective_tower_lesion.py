"""Match one genuine acquisition, remove only the Telos prospective score,
and dispatch each independently reserved action in a disposable Tower clone.
The seed must follow 33 actions of the staged prospective-life runner.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess

from test_rt_n06 import frozen_copy, table

HERE = Path(__file__).resolve().parent
EPOCH = "minimus-autonomous-life"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_pair(src, dst):
    dst.mkdir()
    frozen_copy(src / "native.sqlite3", dst / "native.sqlite3")
    for name in ("world.json", "world.json.snapshots", "world.json.events"):
        path = src / name
        if path.is_dir():
            shutil.copytree(path, dst / name)
        elif path.is_file():
            shutil.copyfile(path, dst / name)


def compare(a, b, lesion):
    assert a["observation"] == b["observation"]
    assert a["memory"] == b["memory"]
    assert a["offer_packet_sha256"] == b["offer_packet_sha256"]
    assert a["retrieval"] == b["retrieval"]
    assert a["goals"] == b["goals"]
    assert a["offers"].keys() == b["offers"].keys()
    for key in a["offers"]:
        left, right = dict(a["offers"][key]), dict(b["offers"][key])
        x, y = left.pop("final_score"), right.pop("final_score")
        assert left == right, (key, left, right)
        delta = a["goals"]["scores"][key] if lesion else 0.
        assert math.isclose(x - y, delta, abs_tol=1e-12, rel_tol=1e-12)
    if not lesion:
        assert a["choice"] == b["choice"]
        assert a["offers"] == b["offers"]


def main(a):
    a.out.mkdir()
    original = a.seed
    seed = a.out / "matched"
    key = original / "source.key"
    phase = "MINIMUS_TEST_LESION_PROSPECTIVE_SCORE"
    common = dict(os.environ, PRETORIUS_EXPERIMENTAL_PROSPECTIVE="1")
    common.pop(phase, None)

    def host(folder, exe, mode, value=None):
        env = dict(common)
        if value is not None:
            env[phase] = value
        proc = subprocess.run(
            ["node", str(HERE / "tower_provider/tower_lifecycle.js"), str(a.tower),
             str(folder / "world.json"), EPOCH, str(folder / "native.sqlite3"),
             str(exe), str(key), mode], env=env, capture_output=True, text=True, timeout=180)
        assert proc.returncode == 0, (mode, proc.stderr)
        return json.loads(proc.stdout)

    copy_pair(original, seed)
    db = seed / "native.sqlite3"
    ((count,),) = table(db, "SELECT count(*) FROM policy_decisions WHERE trigger='native_situated_source_choice'")
    assert count == 33
    observed = host(seed, a.exe, "observe")
    assert observed["observed_only"] and observed["pending"] is None
    assert table(db, "SELECT count(*) FROM policy_decisions WHERE trigger='native_situated_source_choice'")[0][0] == count
    original_world_hash = digest(seed / "world.json")
    observed_again = host(seed, a.exe, "observe")
    assert observed_again == dict(observed, admitted=[])
    assert digest(seed / "world.json") == original_world_hash
    observed_db_hash = digest(db)
    result, dispatch = {}, {}
    for label, exe, value in (("intact", a.exe, "1"), ("sham", a.fault, "0"),
                              ("lesion", a.fault, "1"), ("restored", a.fault, None)):
        folder = a.out / label
        copy_pair(seed, folder)
        local = folder / "native.sqlite3"
        assert digest(folder / "world.json") == original_world_hash
        # frozen_copy uses SQLite's backup API, whose page-1 bookkeeping can
        # change. Compare logical content, not the serialized backup bytes.
        with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as c, sqlite3.connect(local.as_uri()+"?mode=ro", uri=True) as d:
            assert hashlib.sha256("\n".join(c.iterdump()).encode()).digest() == hashlib.sha256("\n".join(d.iterdump()).encode()).digest()
        reserved = host(folder, exe, "reserve", value)
        assert reserved["reserved_only"] and not reserved["admitted"]
        pending = reserved["pending"]
        pid = pending["policy"]
        action = pending["choice"]
        ((tick, raw),) = table(local, "SELECT tick,state_pressure_json FROM policy_decisions WHERE id=?", (pid,))
        audit = json.loads(raw)
        assert tick == 86
        result[label] = dict(observation=observed["observation_event_id"],
                             memory=audit["observation_memory_id"],
                             offer_packet_sha256=audit["source_packet_sha256"],
                             retrieval=audit["shared_direct_memory_scores"],
                             goals=audit["prospective_goals"],
                             offers=audit["offer_appraisals"], choice=action)

        terminal = host(folder, exe, "cycle", value)
        assert terminal["policy"] == pid and terminal["selected"] == action
        assert terminal["terminal"] and terminal["completed"] and not terminal["failed"], terminal
        ((proof,),) = table(local, "SELECT value FROM meta WHERE key=?", ("small-tower:native-verified-outcome:" + pid,))
        signed = json.loads(proof)
        assert signed["status"] == "kept" and len(signed["source_sha256"]) == 64
        dispatch[label] = dict(policy=pid, selected=action, status=signed["status"],
                               operation=signed["operation"], source_sha256=signed["source_sha256"])

    assert digest(db) == observed_db_hash and digest(seed / "world.json") == original_world_hash
    for label in ("sham", "lesion", "restored"):
        compare(result["intact"], result[label], label == "lesion")
    assert result["intact"]["choice"] == "move_kitchen"
    assert result["lesion"]["choice"] == "meet_carrier"
    summary = dict(tick=86, matched_observation=observed["observation_event_id"],
                   saved_state_sha256=observed_db_hash, world_sha256=original_world_hash,
                   matched_nonprospective_terms=True, seed_unchanged=True, dispatch=dispatch,
                   pressure={k:v for k,v in result["intact"]["goals"]["scores"].items() if v},
                   scores={label:{k: v["final_score"] for k,v in case["offers"].items()}
                           for label,case in result.items()})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("tower", "seed", "exe", "fault", "out"):
        p.add_argument("--" + arg, required=True, type=lambda s: Path(s).resolve())
    main(p.parse_args())

"""05A. Run from repo root with the verified Small Tower source directory."""
import json
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from doctor_lives.small_tower import SmallTowerSource, initialize_tower, _bind
from doctor_lives.organs import SixOrganRuntime
from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
from doctor_lives.tower_affectus import advance, weather_for, _META
from doctor_lives.lab_runtime import _exclusive_host
from doctor_lives.neural import DEFAULT_CONFIG


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def phase(source, folder, seed):
    state, world = folder/"brain", folder/"world.json"
    if seed:
        config = dict(DEFAULT_CONFIG, neurons=128, sensory_dim=64,
                      avg_recurrent_degree=8, input_degree=4,
                      action_population_size=8, seed=1842)
        initialize_tower(state, source, world, epoch="weather05a", neural_config=config)
    with _exclusive_host(state, world):
        rt = SixOrganRuntime.open(state)
        provider = SmallTowerSource(source, world)
        _bind(rt, provider, provider.snapshot())
        store = rt._port.brain.store
        observation = provider.observe()
        path = folder/"cursor.json"
        if seed:
            port = VirtualWorldEnvironmentPort(rt, provider, authorized=True)
            mid = port._admit(observation, kind="observation").memory_id
            rt.synthetic_ipseity.tower_experience().acquisition(mid)
        else:
            saved = json.loads(path.read_text())
            mid = saved["mid"]
        ref = store.get_memory(mid)["source"]
        key = "affectus:tower-event:" + sha256(ref.encode()).hexdigest()

        def snapshot():
            with store.transaction() as db:
                count = db.execute("SELECT count(*) FROM meta WHERE key LIKE 'affectus:tower-event:%'").fetchone()[0]
            return dict(mid=mid, receipt=store.meta(key), count=count,
                        envelope=store.meta(_META), version=store.state_version)

        before = snapshot()
        if seed:
            check(before["count"] == 0, "dirty founder")
        else:
            check(before == saved, "checkpoint drift")
        weather, result = advance(rt, provider, observation, mid)
        after = snapshot()
        check(result.replay == (not seed) and result.tick == weather.tick == 1, "wrong tick")
        check(after["count"] == 1 and json.loads(after["receipt"])["source_record"]["memory_id"] == mid,
              "receipt mismatch")
        if seed:
            rt.checkpoint()
            path.write_text(json.dumps(after))
            return
        check(after == before, "replay changed state")
        conflict = weather.driver("goal_progress", 1.0, ref)
        try:
            weather.step(2, (conflict,), authorized=True, tower_memory_id=mid)
        except PermissionError as error:
            check("Conflicting Tower weather replay" in str(error), "wrong refusal")
        else:
            raise RuntimeError("changed driver accepted")
        check(snapshot() == before and weather.snapshot_digest() == weather_for(rt).snapshot_digest(),
              "conflict mutated weather")
        print(json.dumps(dict(source_receipts=after["count"], tick=weather.tick,
                              replay=result.replay, version_delta=after["version"]-before["version"],
                              envelope_equal=True, conflict_rejected=True), indent=2))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        with tempfile.TemporaryDirectory() as folder:
            for mode in ("seed", "replay"):
                subprocess.run([sys.executable, __file__, sys.argv[1], folder, mode], check=True)
    else:
        phase(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3] == "seed")

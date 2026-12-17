"""Matched native Tier-1 pressure probe, not full 1.0 ownership parity."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

RUNTIME = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RUNTIME))
from test_autonomous_tower_life import KEY
from test_rt_n01 import envelope
from test_rt_n06 import frozen_copy, table

def jsrun(*args, env):
    p = subprocess.run(["node", *map(str,args)], env=env, capture_output=True,
                       text=True, timeout=180, check=True)
    return json.loads(p.stdout) if p.stdout else None

def main(a):
    sys.path.insert(0, str(a.root))
    from doctor_lives.small_tower import initialize_tower, SmallTowerSource
    from doctor_lives.organs import SixOrganRuntime
    from doctor_lives.neural import ACTIONS
    a.out.mkdir()
    calibrated = a.seed_run is not None
    epoch = "minimus-autonomous-life"
    world, db = a.out/"world.json", a.out/"native.sqlite3"
    env = dict(os.environ, PRETORIUS_EXPERIMENTAL_PROSPECTIVE="1")
    env.pop("MINIMUS_PROBE_MUTE_PROSPECTIVE_GOAL", None)
    env.pop("MINIMUS_PROBE_CALIBRATE_REST", None)
    key = a.out/"source.key"
    def call(exe, *args):
        return json.loads(subprocess.check_output([str(exe),*map(str,args)], env=env, timeout=120))
    def host(w, d, mode, exe=a.exe, e=env):
        return jsrun(RUNTIME/"tower_provider/tower_lifecycle.js",a.tower,w,epoch,d,exe,key,mode,env=e)
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    if calibrated:
        original = a.seed_run
        old_db, old_world = original/db.name, original/world.name
        frozen_copy(old_db, db)
        shutil.copyfile(old_world, world)
        shutil.copyfile(original/key.name,key)
        key.chmod(0o600)
        for suffix in (".snapshots",".events"):
            sidecar = old_world.with_name(old_world.name+suffix)
            if sidecar.is_dir():
                shutil.copytree(sidecar,world.with_name(world.name+suffix))
        expected = json.loads(a.natural_result.read_text())
        assert call(a.exe,"certified-fingerprint",db)["state_sha256"]==expected["seed"]
        assert sha(world)==expected["world_sha256"]
        observed = host(world,db,"observe")
        assert observed["observed_only"] and observed["pending"] is None and observed["admitted"] == []
    else:
        founder = a.out/"founder"
        initialize_tower(founder, a.tower, world, epoch=epoch)
        rt = SixOrganRuntime.open(founder)
        brain = rt._port.brain
        jsrun('-e', """
const path=require('node:path');const root=process.argv[1],file=process.argv[2];
    const S=require(path.join(root,'src/store'));const H=require(path.join(root,'src/history'));
    const s=S.load(file,H.externalIdentity(path.join(root,'identity.json')),H.readCanon(path.join(root,'canon/Pretorius_v12_450_Events_Complete.jsonl')));
    if(s.activity||s.location!=='bedchamber')throw Error('unexpected founder');
    s.needs.energy=12;s.needs.hunger=18;S.save(file,s);
    """, a.tower, world, env=env)
        source, pack = a.out/"source.sqlite3", a.out/"start.minp"
        frozen_copy(brain.store.path, source)
        with sqlite3.connect(source) as conn:
            conn.execute("CREATE TABLE minimus_native_sources(source_id TEXT PRIMARY KEY NOT NULL,source_type TEXT NOT NULL,key_hex TEXT NOT NULL)")
            conn.execute("INSERT INTO minimus_native_sources VALUES('small-tower','world',?)",(KEY,))
        pack.write_bytes(envelope(brain.neural,brain.neural_path.read_bytes(),ACTIONS))
        key.write_text(KEY)
        key.chmod(0o600)
        call(a.exe,'init-certified-quiet',db,source,pack,sha(pack),call(a.exe,'certified-quiet-source-digest',source)['custody_sha256'])
        for i in range(11):
            step = host(world, db, "cycle")
            assert step["terminal"]
        observed = host(world, db, "observe")
        assert observed["observed_only"] and observed["pending"] is None
    seed = call(a.exe, "certified-fingerprint", db)["state_sha256"]
    world_digest = sha(world)
    goal, desc = table(db,"SELECT id,description FROM commitments WHERE status='open' AND description='return to bedchamber to sleep'")[0]
    [prior] = table(db, "SELECT value FROM meta WHERE key=?", ("telos:tower-prospective:"+goal,))
    prior = json.loads(prior[0])
    history_key = "ipseity:tower-history:prospective:" + goal
    [frame] = table(db,"SELECT value FROM meta WHERE key=?",(history_key,))[0]
    assert json.loads(frame)["content"][0]["text"] == "I intend to "+desc+"."
    arms = {}
    for label in ("intact","muted","sham","restored"):
        dst = a.out/label
        dst.mkdir()
        d, w = dst/db.name, dst/world.name
        frozen_copy(db, d)
        shutil.copyfile(world, w)
        for suffix in (".snapshots",".events"):
            sidecar = world.with_name(world.name+suffix)
            if sidecar.is_dir():
                shutil.copytree(sidecar,w.with_name(w.name+suffix))
        assert call(a.exe,"certified-fingerprint",d)["state_sha256"] == seed
        assert sha(w) == world_digest
        e = dict(env)
        if label == "muted":
            e["MINIMUS_PROBE_MUTE_PROSPECTIVE_GOAL"] = goal
        if label == "sham":
            e["MINIMUS_PROBE_MUTE_PROSPECTIVE_GOAL"] = "nonexistent-test-control"
        if calibrated:
            e["MINIMUS_PROBE_CALIBRATE_REST"] = "1"
        actor = a.exe if label == "intact" and not calibrated else a.probe
        reserved = host(w,d,"reserve",actor,e)
        assert reserved["admitted"] == []
        pid = reserved["pending"]["policy"]
        choice = reserved["pending"]["choice"]
        audit = json.loads(table(d,"SELECT state_pressure_json FROM policy_decisions WHERE id=?",(pid,))[0][0])
        p = audit["prospective_goals"]
        assert audit["observation_memory_id"] == table(db,"SELECT id FROM memories WHERE source=?",(f"virtual-world:small-tower:{epoch}:observation:"+observed["observation_event_id"],))[0][0]
        offers = audit["offer_appraisals"]
        numeric = {k:{n:v[n] for n in ("base","regulatory","specific_pressure","developmental_pressure","procedural_pressure","dream_attention_pressure","final_score")} for k,v in offers.items()}
        assert choice == min(numeric,key=lambda k:(-numeric[k]["final_score"],k))
        assert goal in p["active_ids"] and goal not in p["deferred_owned_goals"]
        assert table(d,"SELECT value FROM meta WHERE key=?",(history_key,))[0][0]==frame
        ran = host(w,d,"cycle",actor,e)
        assert ran["selected"]==choice and ran["policy"]==pid and ran["completed"]
        physical = SmallTowerSource(a.tower,w)
        [event] = [event for event in physical.snapshot()["events"] if event["policyRef"]==pid and event["kind"]=="completed"]
        receipt = physical.event_receipt(event)
        assert physical.verify_receipt(receipt)
        status = table(d,"SELECT status FROM commitments WHERE id=?",(goal,))[0][0]
        arms[label] = dict(choice=choice, exact_oper=event["operation"], goal_status=status,
                           offers=numeric, scores=p["scores"], links=p["links"], active=p["active_ids"], deferred=p["deferred_owned_goals"])
        (dst/"receipts.json").write_text(json.dumps(dict(reserved=reserved,cycle=ran,event=event,prospective=p),indent=2)+"\n")
    assert arms["intact"] == arms["sham"] == arms["restored"]
    base, muted = arms["intact"], arms["muted"]
    assert goal in base["links"]["sleep"] and goal not in muted["links"]["sleep"]
    assert base["goal_status"]=="kept" and muted["goal_status"]=="open"
    assert base["active"]==muted["active"] and base["deferred"]==muted["deferred"]
    for name, v in base["offers"].items():
        for k in v:
            if k != "final_score":
                assert v[k]==muted["offers"][name][k],(name,k,v[k],muted["offers"][name][k])
        assert math.isclose(v["final_score"]-muted["offers"][name]["final_score"],
                            base["scores"][name]-muted["scores"][name],abs_tol=1e-12)
    assert base["scores"]["sleep"]>muted["scores"]["sleep"]
    if calibrated:
        assert base["choice"]=="sleep" and muted["choice"]=="rest"
        for label, arm in arms.items():
            natural_arm = expected["arms"][label]
            for name,v in arm["offers"].items():
                want = natural_arm["offers"][name]["final_score"]+(.025 if name=="rest" else 0.)
                assert math.isclose(want,v["final_score"],abs_tol=1e-12)

    assert call(a.exe,"certified-fingerprint",db)["state_sha256"]==seed and sha(world)==world_digest
    print(json.dumps(dict(seed=seed,world_sha256=world_digest,goal=goal,description=desc,prior=prior,
                     calibration_rest_delta=.025 if calibrated else 0., exact_controls=True, winner_changed=base["choice"]!=muted["choice"],arms=arms), indent=2))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for x in ("root","tower","exe","probe","out"):
        p.add_argument("--"+x,type=lambda s:Path(s).resolve(),required=True)
    p.add_argument("--seed-run",type=lambda s:Path(s).resolve())
    p.add_argument("--natural-result",type=lambda s:Path(s).resolve())
    a = p.parse_args()
    assert (a.seed_run is None) == (a.natural_result is None)
    main(a)

"""Compare an opt-in relationship-pressure gate on one acquired wake."""
import hashlib
import json
import math
import os
import shutil
import subprocess

from test_rt_n06 import frozen_copy, table


def probe(a, db, world, epoch, key, native, here, cycle):
    setting = "PRETORIUS_EXPERIMENTAL_INHERITED_OFFER_CONTEXT"
    env = dict(os.environ)
    env.pop(setting, None)

    def digest(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()

    def fork(src, w, label):
        root = a.out / f"offer-probe-{cycle}-{label}"
        root.mkdir()
        dst, w2 = root / db.name, root / world.name
        frozen_copy(src, dst)
        shutil.copyfile(w, w2)
        for suffix in (".snapshots", ".events"):
            side = w.with_name(w.name + suffix)
            if side.is_dir():
                shutil.copytree(side, w2.with_name(w2.name + suffix))
        return dst, w2

    def run(d, w, exe, mode, mode_env):
        p = subprocess.run(["node", str(here/"tower_provider/tower_lifecycle.js"),
                            str(a.tower), str(w), epoch, str(d), str(exe), str(key), mode],
                           env=mode_env, capture_output=True, text=True, timeout=180)
        assert p.returncode == 0, (mode, p.returncode, p.stderr)
        return json.loads(p.stdout)

    original = digest(db), digest(world)
    seed, seedw = fork(db, world, "seed")
    obs = run(seed, seedw, a.exe, "observe", env)
    assert obs["observed_only"] and obs["pending"] is None
    sealed = digest(seed), digest(seedw)
    matched = native("certified-fingerprint", seed)["state_sha256"]
    assert run(seed, seedw, a.exe, "observe", env) == dict(obs, admitted=[])
    src = f'virtual-world:small-tower:{epoch}:observation:{obs["observation_event_id"]}'
    ((mid, eid, text),) = table(seed, "SELECT id,source_event_id,text FROM memories WHERE source=? AND external=0", (src,))
    outcomes = {}
    for label, exe, value in (("baseline", a.exe, None), ("sham", a.fault, "0"),
                              ("candidate", a.fault, "1"), ("restored", a.fault, None)):
        d, w = fork(seed, seedw, label)
        assert native("certified-fingerprint", d)["state_sha256"] == matched and digest(w) == sealed[1]
        mode_env = dict(env)
        if value is not None:
            mode_env[setting] = value
        reservation = run(d, w, exe, "reserve", mode_env)
        assert reservation["admitted"] == [] and reservation["reserved_only"]
        pending = reservation["pending"]

        def audit(pid):
            ((raw,),) = table(d, "SELECT state_pressure_json FROM policy_decisions WHERE id=?", (pid,))
            return json.loads(raw)

        info = audit(pending["policy"])
        assert info["observation_memory_id"] == mid
        assert table(d, "SELECT source_event_id,text FROM memories WHERE id=?", (mid,)) == [(eid, text)]
        offers = info["offer_appraisals"]
        assert pending["choice"] == min(offers, key=lambda k: (-offers[k]["final_score"], k))
        applied = run(d, w, exe, "dispatch", mode_env)
        assert applied["dispatched_only"] and applied["pending"] == pending
        assert applied["pulse_receipt"]["requestId"] == "native_"+pending["policy"]
        assert applied["pulse_receipt"]["elapsed"] > 0
        terminal = run(d, w, exe, "cycle", mode_env)
        assert terminal["terminal"] and terminal["policy"] == pending["policy"]
        assert terminal["selected"] == pending["choice"] and terminal["failed"] != terminal["completed"]
        ((status,),) = table(d, "SELECT status FROM commitments WHERE source=?",
                             ("telos:native:tower:"+pending["policy"],))
        assert status == ("kept" if terminal["completed"] else "broken")
        assert native("certified-tower-status", d, epoch)["pending"] is None
        outcomes[label] = dict(choice=pending["choice"], terminal_status=status, offers=offers,
                               query=audit(info["abstract_policy_id"])["raw_decision_text_sha256"],
                               shared=info["shared_direct_memory_scores"])

    on, candidate = outcomes["baseline"], outcomes["candidate"]
    assert on == outcomes["sham"] == outcomes["restored"]
    assert (on["query"],on["shared"]) == (candidate["query"],candidate["shared"])
    assert on["offers"].keys() == candidate["offers"].keys()
    report = {}
    for k, row in on["offers"].items():
        changed = candidate["offers"][k]
        omit = {"state_pressure","specific_pressure","final_score"}
        assert {x:v for x,v in row.items() if x not in omit} == {x:v for x,v in changed.items() if x not in omit}
        original_pressure, new_pressure = row["state_pressure"], changed["state_pressure"]
        assert original_pressure["source_ids"] == new_pressure["source_ids"]
        assert original_pressure["history_input_scores"] == new_pressure["history_input_scores"]
        assert original_pressure["history_retrieval_ids"] == new_pressure["history_retrieval_ids"]
        for family, values in original_pressure["families"].items():
            if family!="history":
                assert new_pressure["families"][family]==values
            else:
                assert all(new_pressure["families"][family][i]<=v+1e-12 for i,v in values.items())
        withheld = new_pressure["inherited_history_pressure_withheld"]
        assert set(withheld) <= set(original_pressure["source_ids"]["history"])
        for m in withheld:
            assert table(seed,"SELECT kind FROM memories WHERE id=?",(m,)) == [("relationship_history",)]
        if not withheld:
            assert original_pressure["families"]==new_pressure["families"]
        assert math.isclose(row["final_score"]-changed["final_score"],
                            row["specific_pressure"]-changed["specific_pressure"],abs_tol=1e-12)
        report[k] = dict(baseline=row["final_score"], candidate=changed["final_score"],
                         history_before=original_pressure["families"]["history"][row["tendency"]],
                         history_after=new_pressure["families"]["history"][row["tendency"]],
                         developmental_pressure=row["developmental_pressure"], held_relationship_ids=withheld)
    assert (digest(db), digest(world)) == original
    assert (digest(seed), digest(seedw)) == sealed
    print(json.dumps(dict(experiment="matched-inherited-offer-context", observed_after_actions=cycle,
                          observation_event=obs["observation_event_id"], observation_text=text,
                          sealed_brain_fingerprint=matched, world_digest=sealed[1],
                          query_digest=on["query"], offers=report,
                          choices={k:v["choice"] for k,v in outcomes.items()},
                          terminal_statuses={k:v["terminal_status"] for k,v in outcomes.items()},
                          exact_sham_restoration=True, original_unchanged=True)), flush=True)

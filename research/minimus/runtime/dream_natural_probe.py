"""Matched dream-attention probe after sleep selected by the ordinary policy.

Offline research runner only. It never advances the original world past the
sealed waking observation; each fork dispatches its own native reservation.
"""
import hashlib
import json
import math
import os
import shutil
import subprocess

from test_rt_n06 import frozen_copy, table


def natural_dream_probe(a, db, world, epoch, key, native, here, receipts):
    prefix = "phantasmagorium:minimus-event:"
    journals = dict(table(db, "SELECT key,value FROM meta WHERE key>=? AND key<?",
                          (prefix, prefix[:-1] + ";")))
    decoded = [json.loads(raw) for raw in journals.values()]
    sleeps = sorted((j for j in decoded if j["operation"] == "sleep"), key=lambda j: j["night"])
    if not sleeps or not sleeps[-1]["recollection_memory_id"]:
        return
    night = sleeps[-1]
    recalled_cues = {cue for j in sleeps if j["recollection_memory_id"] for cue in j["recalled_cue_ids"]}
    control = dict(os.environ)
    control["PRETORIUS_EXPERIMENTAL_DREAM_ASSOCIATION"] = "1"
    for flag in ("ATTENTION", "RETRIEVAL", "IMPACT"):
        control[f"PRETORIUS_EXPERIMENTAL_DREAM_{flag}_LESION"] = "0"

    def run(d, w, mode, env):
        p = subprocess.run(["node", str(here/"tower_provider/tower_lifecycle.js"),
                            str(a.tower), str(w), epoch, str(d), str(a.exe), str(key), mode],
                           env=env, capture_output=True, text=True, timeout=180)
        assert p.returncode == 0, (mode, p.returncode, p.stderr)
        return json.loads(p.stdout)

    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def fork(d, w, label):
        dest = a.out / f'natural-dream-night-{night["night"]}-{label}'
        dest.mkdir()
        d2, w2 = dest / db.name, dest / world.name
        frozen_copy(d, d2)
        shutil.copyfile(w, w2)
        for suffix in (".snapshots", ".events"):
            sidecar = w.with_name(w.name + suffix)
            if sidecar.is_dir():
                shutil.copytree(sidecar, w2.with_name(w2.name+suffix))
        return d2, w2

    original = digest(db), digest(world)
    seed, physical = fork(db, world, "matched")
    observation = run(seed, physical, "observe", control)
    assert observation["observed_only"] and observation["pending"] is None
    assert native("certified-tower-status", seed, epoch)["pending"] is None
    fingerprints = (native("certified-fingerprint", seed)["state_sha256"], digest(physical))
    sealed = digest(seed), digest(physical)
    assert run(seed, physical, "observe", control) == dict(observation, admitted=[])
    assert (digest(seed), digest(physical)) == sealed
    source = "virtual-world:small-tower:"+epoch+":observation:"+observation["observation_event_id"]
    ((mid, eid, body),) = table(seed, "SELECT id,source_event_id,text FROM memories "
                                    "WHERE source=? AND external=0", (source,))
    report = {}
    for label in ("intact", "attention_lesion", "sham", "restored"):
        brain, w = fork(seed, physical, label)
        assert (native("certified-fingerprint", brain)["state_sha256"], digest(w)) == fingerprints
        env = dict(control)
        if label == "attention_lesion":
            env["PRETORIUS_EXPERIMENTAL_DREAM_ATTENTION_LESION"] = "1"
        if label == "restored":
            env.pop("PRETORIUS_EXPERIMENTAL_DREAM_ATTENTION_LESION")
        r = run(brain, w, "reserve", env)
        assert r["admitted"] == [] and r["reserved_only"]
        pending = r["pending"]
        def policy(pid):
            ((raw,),) = table(brain, "SELECT state_pressure_json FROM policy_decisions WHERE id=?", (pid,))
            return json.loads(raw)
        audit = policy(pending["policy"])
        assert audit["observation_memory_id"] == mid
        assert table(brain, "SELECT source_event_id,text FROM memories WHERE id=?", (mid,)) == [(eid, body)]
        abstract = policy(audit["abstract_policy_id"])
        assert audit["dream_context"] == {"memory_id": night["recollection_memory_id"],
                                          "epistemic_status": "dreamed_not_lived", "role": "appraisal_context"}
        offers = audit["offer_appraisals"]
        assert pending["choice"] == min(offers, key=lambda k: (-offers[k]["final_score"], k))
        for v in offers.values():
            assert 0 <= v["dream_attention_pressure"] <= .010000001
            if v["dream_attention_pressure"]:
                assert v["dream_attention_memory_id"] in recalled_cues
                assert v["dream_attention_memory_id"] in v["state_pressure"]["source_ids"]["history"]
                assert table(brain, "SELECT external,evidence_class FROM memories WHERE id=?",
                             (v["dream_attention_memory_id"],)) == [(0, "lived_runtime_memory")]
        applied = run(brain, w, "dispatch", env)
        assert applied["dispatched_only"] and applied["pending"] == pending
        assert applied["pulse_receipt"]["requestId"] == "native_"+pending["policy"]
        assert applied["pulse_receipt"]["elapsed"] > 0
        terminal = run(brain, w, "cycle", env)
        assert terminal["terminal"] and terminal["policy"] == pending["policy"]
        assert terminal["selected"] == pending["choice"] and terminal["completed"] != terminal["failed"]
        ((status,),) = table(brain, "SELECT status FROM commitments WHERE source=?",
                             ("telos:native:tower:"+pending["policy"],))
        assert status == ("kept" if terminal["completed"] else "broken")
        assert native("certified-tower-status", brain, epoch)["pending"] is None
        report[label] = dict(terminal_status=status, choice=pending["choice"], offers=offers,
                             query=abstract["raw_decision_text_sha256"],
                             shared=audit["shared_direct_memory_scores"],
                             verified_dispatch=True)
    on, off = report["intact"], report["attention_lesion"]
    assert on == report["sham"] == report["restored"]
    assert (on["shared"], on["query"]) == (off["shared"], off["query"])
    assert on["offers"].keys() == off["offers"].keys()
    compact = {}
    for name, row in on["offers"].items():
        altered = off["offers"][name]
        assert {k:v for k,v in row.items() if k not in ("final_score", "dream_attention_pressure", "dream_attention_memory_id")} == {
            k:v for k,v in altered.items() if k not in ("final_score", "dream_attention_pressure", "dream_attention_memory_id")}
        pressure = row["dream_attention_pressure"]
        assert altered["dream_attention_pressure"] == 0 and altered["dream_attention_memory_id"] is None
        assert math.isclose(row["final_score"]-altered["final_score"], pressure, abs_tol=1e-12)
        compact[name] = dict(intact=row["final_score"], lesion=altered["final_score"],
                             attention=pressure, lived_cue=row["dream_attention_memory_id"])
    assert (digest(db), digest(world)) == original
    assert (digest(seed), digest(physical)) == sealed
    receipts.append(night["night"])
    print(json.dumps(dict(experiment="natural-dream-attention", dream_night=night["night"],
                          recalled_night=night["recalled_night"], observation_event=observation["observation_event_id"],
                          sealed_brain_fingerprint=fingerprints[0], sealed_world_digest=fingerprints[1],
                          query_digest=on["query"], exact_sham_restoration=True, offers=compact,
                          choices={k:v["choice"] for k,v in report.items()}, terminal_statuses={k:v["terminal_status"] for k,v in report.items()},
                          four_custodied_dispatches=True,
                          winner_changed=on["choice"] != off["choice"])), flush=True)

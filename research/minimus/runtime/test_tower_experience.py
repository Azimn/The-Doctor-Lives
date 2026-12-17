"""Differential tests of native Noesis outcome and procedure appraisal.

The arithmetic oracle is the actual pinned original Python donor, not a
translation of the new native code. Pure controls and authentic life
comparisons are deliberately reported separately.
"""
import argparse
import ctypes as C
import json
import pathlib
import random
import sqlite3
import subprocess
import sys
import tempfile
from test_tower_life_outcomes import verify_outcome_account

HERE = pathlib.Path(__file__).resolve().parent
ID = 101
ACTION = 65
RECENT = 4
ROOM = "I am in my bedchamber."
OTHER = "I am in my kitchen and hearth."


class Episode(C.Structure):
    _fields_ = [
        ("sequence", C.c_uint64),
        ("rank", C.c_uint),
        ("valid", C.c_int),
        ("success", C.c_int),
        ("same_room", C.c_int),
        ("unchanged", C.c_int),
        ("action", C.c_char * ACTION),
        ("memory", C.c_char * ID),
    ]


class Appraisal(C.Structure):
    _fields_ = [
        ("development", C.c_double),
        ("procedure", C.c_double),
        ("development_count", C.c_uint),
        ("procedure_count", C.c_uint),
        ("development_ids", (C.c_char * ID) * RECENT),
        ("procedure_ids", (C.c_char * ID) * (2 * RECENT)),
    ]


BRIDGE = r"""
#include "tower_experience.h"
#include <stdlib.h>
int compare(const char *const *keys,size_t n,const TxEpisode *e,size_t count,TxAppraisal *out){
 TxState *s=malloc(sizeof *s);
 size_t i;
 int rc=-1;
 if(!s||tx_init(s,keys,n))goto done;
 for(i=0;i<count;i++)if(tx_feed(s,&e[i]))goto done;
 if(tx_begin_procedure(s))goto done;
 for(i=0;i<count;i++)if(tx_feed_procedure(s,&e[i]))goto done;
 rc=tx_finish(s,out);
 done:free(s);return rc;
}
int transition_control(int which){
 TxState *s=malloc(sizeof *s);
 TxAppraisal a[1];
 TxEpisode e={0};
 const char *keys[]={"read"};
 int rc=-99;
 if(!s||tx_init(s,keys,1))goto done;
 e.sequence=1;
 switch(which){
 case 0:rc=tx_finish(s,a);break;
 case 1:rc=tx_feed_procedure(s,&e);break;
 case 2:e.sequence=0;rc=tx_feed(s,&e);break;
 case 3:if(tx_feed(s,&e))goto done;rc=tx_feed(s,&e);break;
 case 4:e.valid=2;rc=tx_feed(s,&e);break;
 case 5:e.success=1;rc=tx_feed(s,&e);break;
 case 6:if(tx_feed(s,&e)||tx_begin_procedure(s))goto done;rc=tx_finish(s,a);break;
 case 7:if(tx_begin_procedure(s))goto done;rc=tx_feed(s,&e);break;
 case 8:if(tx_feed(s,&e)||tx_begin_procedure(s))goto done;e.sequence=2;rc=tx_feed_procedure(s,&e);break;
 case 9:if(tx_begin_procedure(s)||tx_finish(s,a))goto done;rc=tx_finish(s,a);break;
 }
 done:free(s);return rc;
}
"""


def donor():
    from doctor_lives.tower_development import _appraise
    from doctor_lives.tower_procedure import appraise
    return _appraise, appraise


def expected(episodes, keys):
    developmental, procedural = donor()
    # Each source sequence is distinct and chronological. Archived or
    # unowned episodes are excluded from development and cut procedures.
    recent = [
        (e["action"], e["success"], e["memory"], str(e["sequence"]))
        for e in reversed(episodes)
        if e["valid"] and e["rank"] <= 64 and e["same_room"]
        and not e["action"].startswith("move_")
    ]
    last = episodes[-1] if episodes else None
    suppress = (
        last["action"] if last and last["valid"] and last["success"]
        and last["unchanged"] and last["rank"] <= 64 else None
    )
    dev, dev_ids = developmental(recent, keys, repeated_unchanged=suppress)
    surviving = []
    for e in episodes:
        if not e["valid"]:
            surviving = []
            continue
        surviving.append({
            "action": e["action"],
            "success": e["success"],
            "room": ROOM if e["same_room"] else (
                None if e["action"].startswith("move_") else OTHER
            ),
            "memory_id": e["memory"],
            "source": str(e["sequence"]),
        })
    proc, proc_ids = procedural(surviving, ROOM, keys)
    return dev, dev_ids, proc, proc_ids


def sample(sequence, action="read", success=True, same_room=True,
           unchanged=False, rank=1, valid=True):
    if not valid:
        return dict(sequence=sequence, rank=0, valid=False, success=False,
                    same_room=False, unchanged=False, action="", memory="")
    if action.startswith("move_"):
        same_room = False
        unchanged = False
    return dict(sequence=sequence, rank=rank, valid=True, success=success,
                same_room=same_room, unchanged=unchanged, action=action,
                memory="memory_" + str(sequence))


def run_kernel(root, cc):
    sys.path.insert(0, str(root))
    with tempfile.TemporaryDirectory() as folder:
        folder = pathlib.Path(folder)
        bridge = folder / "compare.c"
        bridge.write_text(BRIDGE)
        libfile = folder / "appraisal.so"
        subprocess.run([
            cc, "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror", "-pedantic",
            "-shared", "-fPIC", "-I", str(HERE),
            str(HERE / "tower_experience.c"), str(bridge), "-o", str(libfile),
        ], check=True)
        lib = C.CDLL(str(libfile))
        compare = lib.compare
        compare.argtypes = [
            C.POINTER(C.c_char_p), C.c_size_t, C.POINTER(Episode),
            C.c_size_t, C.POINTER(Appraisal),
        ]
        compare.restype = C.c_int
        lib.transition_control.argtypes = [C.c_int]
        lib.transition_control.restype = C.c_int

        def call(episodes, keys, expected_code=0):
            raw = (Episode * len(episodes))(*[
                Episode(
                    e["sequence"], e["rank"], e["valid"], e["success"],
                    e["same_room"], e["unchanged"], e["action"].encode(),
                    e["memory"].encode(),
                ) for e in episodes
            ])
            offers = (C.c_char_p * len(keys))(*(k.encode() for k in keys))
            result = (Appraisal * len(keys))()
            rc = compare(offers, len(keys), raw, len(raw), result)
            assert rc == expected_code, (episodes, keys, rc)
            if rc:
                return None
            output = [
                { "development": a.development, "procedure": a.procedure,
                  "development_ids": [bytes(a.development_ids[i]).split(b"\0")[0].decode()
                                      for i in range(a.development_count)],
                  "procedure_ids": [bytes(a.procedure_ids[i]).split(b"\0")[0].decode()
                                    for i in range(a.procedure_count)] }
                for a in result
            ]
            d, di, p, pi = expected(episodes, keys)
            for key, item in zip(keys, output):
                assert abs(item["development"] - d[key]) < 1e-14, (key, episodes, item, d)
                assert abs(item["procedure"] - p[key]) < 1e-14, (key, episodes, item, p)
                assert item["development_ids"] == di[key], (key, item, di)
                assert item["procedure_ids"] == pi[key], (key, item, pi)
            return dict(zip(keys, output))

        keys = ["read", "work", "rest", "move_garden"]
        assert call([], keys)["read"]["development"] == 0.
        assert call([sample(1)], keys)["read"]["development"] == .015
        assert call([sample(1, success=False)], keys)["read"]["development"] == -.05
        assert call([sample(1, unchanged=True)], keys)["read"]["development"] == 0.
        assert call([sample(1, success=False), sample(2, unchanged=True)], keys)["read"]["development"] == -.025
        assert call([sample(i, success=False) for i in range(1, 8)], keys)["read"]["development"] == -.08
        assert call([sample(1, rank=65)], keys)["read"]["development"] == 0.
        practice = [
            sample(1), sample(2, "work"), sample(3),
            sample(4, "work"), sample(5),
        ]
        assert call(practice, keys)["work"]["procedure"] == .025
        assert call(practice[:-2] + [sample(4, valid=False), sample(5)], keys)["work"]["procedure"] == 0.
        reversed_practice = practice + [sample(6, "work", success=False), sample(7)]
        assert call(reversed_practice, keys)["work"]["procedure"] == 0.
        assert call(practice + [sample(6, "move_garden")], keys)["work"]["procedure"] == 0.
        assert call(practice + [sample(6, same_room=False)], keys)["work"]["procedure"] == 0.
        assert call(practice, ["work"])["work"]["procedure"] == .025
        # Long stream, with prior valid practices still available beyond
        # the development family's separate 64-outcome window.
        history = [sample(1, rank=300), sample(2, "work", rank=299),
                   sample(3, rank=298), sample(4, "work", rank=297)]
        history += [sample(i, "rest", rank=max(1, 302-i)) for i in range(5, 301)]
        history += [sample(301)]
        assert call(history, keys)["work"]["procedure"] == .025
        assert call(history, keys)["work"]["development"] == 0.
        for which in range(10):
            assert lib.transition_control(which) == -1, which
        call([sample(1), sample(1)], keys, -1)
        call([sample(2), sample(1)], keys, -1)
        call([sample(1)], ["read", "read"], -1)
        call([sample(1)], [], -1)

        rng = random.Random(1842)
        actions = ["read", "work", "rest", "eat", "sleep", "move_garden", "diary"]
        cases = 1500
        nonzero_dev = nonzero_proc = 0
        for _ in range(cases):
            count = rng.randrange(150)
            seq = 0
            history = []
            for i in range(count):
                seq += rng.randrange(1, 5)
                same = rng.random() < .8
                history.append(sample(
                    seq, rng.choice(actions), rng.random() < .78,
                    same, same and i == count-1 and rng.random() < .5,
                    count-i, rng.random() > .06,
                ))
            feasible = rng.sample(actions, rng.randrange(1, len(actions)+1))
            out = call(history, feasible)
            nonzero_dev += any(a["development"] != 0. for a in out.values())
            nonzero_proc += any(a["procedure"] != 0. for a in out.values())
        assert nonzero_dev and nonzero_proc
        print(json.dumps(dict(
            independent_donor_appraisal_cases=cases,
            controlled_reliability_and_procedure_cases=15,
            invalid_transition_controls=14,
            random_cases_with_development=nonzero_dev,
            random_cases_with_procedure=nonzero_proc,
            motor_authority=False,
        )))


def rows(db, sql, args=()):
    with sqlite3.connect(db) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute(sql, args)]


def room(text):
    from doctor_lives.tower_development import _room
    return _room(text)



def verify_supply_provenance(db, policy, audit, candidate_ids, selected_ids, epoch):
    """Compare applied remembered-supply pressure to the pinned donor.

    Context IDs must reach the owning policy and selected thought.  A supply
    pressure only counts as applied when it strictly raises regulation.
    """
    from doctor_lives.tower_regulation import (
        SUPPLY_CUES, supply_appraisal, supply_route, trade_appraisal,
    )
    supply = audit["remembered_supply"]
    offers = audit["offer_appraisals"]
    applied = supply["applied_offer_keys"]
    assert applied == sorted(set(applied)) and set(applied) <= set(offers)
    prefix = "virtual-world:small-tower:" + epoch + ":"
    def memory(mid, kind):
        records = rows(db, """
            SELECT m.text,m.source,m.created_tick,m.external,m.evidence_class,
                   e.source AS event_source,e.tick AS event_tick
            FROM memories m JOIN events e ON e.id=m.source_event_id
            WHERE m.id=?
        """, (mid,))
        assert len(records) == 1, (policy["id"], mid)
        record = records[0]
        assert record["source"].startswith(prefix + kind + ":")
        assert record["source"] == record["event_source"]
        assert record["created_tick"] == record["event_tick"] <= policy["tick"]
        assert record["external"] == 0 and record["evidence_class"] == "lived_runtime_memory"
        return record
    shelf = supply["source_memory_id"]
    completed = supply["completed_memory_ids"]
    garden = supply["last_garden_memory_id"]
    elapsed = supply["route_elapsed_lower_bound"]
    assert isinstance(elapsed, int) and elapsed >= 0
    if not supply["route_cadence_implemented"]:
        assert elapsed == 0
    if shelf is None:
        assert not completed and not applied
        return 0
    store = memory(shelf, "observation")
    assert "I can see Stores shelf." in store["text"]
    texts = set()
    for mid in completed:
        item = memory(mid, "action")
        assert item["created_tick"] > store["created_tick"]
        assert item["text"] in {cue[2] for cue in SUPPLY_CUES}
        texts.add(item["text"])
    refs = {shelf, *completed}
    garden_offers = None
    if garden is not None:
        refs.add(garden)
        record = memory(garden, "observation")
        # Developmental room() returns the full sentence; prospective
        # room identity is the normalized key used by supply regulation.
        from doctor_lives.tower_prospective import _room as prospective_room
        assert prospective_room(record["text"]) == "garden", (policy["id"], record["text"])
        gp = rows(db, "SELECT tick,state_pressure_json FROM policy_decisions WHERE id=?",
                  (supply["last_garden_policy_id"],))
        assert len(gp) == 1 and gp[0]["tick"] == record["created_tick"]
        ga = json.loads(gp[0]["state_pressure_json"])
        assert ga["observation_memory_id"] == garden
        garden_offers = set(ga["offer_appraisals"])
        mask = sum(1 << i for i, cue in enumerate(SUPPLY_CUES) if cue[1] in garden_offers)
        assert mask == supply["last_garden_offer_mask"]
        current = supply.get("cadence_elapsed")
        previous = ga["remembered_supply"].get("cadence_elapsed")
        if current is not None and previous is not None:
            assert supply["route_cadence_implemented"] is True
            assert elapsed == current - previous
        else:
            assert supply["route_cadence_implemented"] is False and elapsed == 0
    else:
        assert supply["route_cadence_implemented"] is False and elapsed == 0
    expected = supply_appraisal(store["text"], texts, set(offers))
    expected.update(trade_appraisal(store["text"], set(offers)))
    expected.update(supply_route(store["text"], texts, set(offers), garden_offers, elapsed))
    assert refs <= candidate_ids, (policy["id"], refs, candidate_ids)
    for key, amount in expected.items():
        assert offers[key]["regulatory"] >= amount
    for key in applied:
        assert key in expected and abs(offers[key]["regulatory"] - expected[key]) < 1e-13
    if policy["selected_action"] in applied:
        assert refs <= selected_ids, (policy["id"], refs, selected_ids)
        thought = rows(db, """
            SELECT source_record_ids_json FROM thoughts
            WHERE generated_by='native_situated_source_choice:'||?
        """, (policy["id"],))
        assert len(thought) == 1 and refs <= set(json.loads(thought[0]["source_record_ids_json"]))
    return len(applied)

def verify_lived_appraisals(db, provider, epoch):
    """Independent actual-receipt comparison at each committed choice.

    Later actions are excluded using their original canonical acquisition
    tick, not the test runner's clock. Only already-admitted outcome records
    may participate. This test never chooses or rewrites an activity.
    """
    developmental, procedural = donor()
    policies = rows(db, """
        SELECT p.id,p.tick,p.selected_action,p.state_pressure_json,
               p.action_scores_json,p.candidate_record_ids_json,p.selected_record_ids_json,
               m.text AS observation
        FROM policy_decisions p JOIN memories m
          ON m.id=json_extract(p.state_pressure_json,'$.observation_memory_id')
        WHERE p.trigger='native_situated_source_choice'
        ORDER BY p.tick,p.id
    """)
    completed = rows(db, """
        SELECT p.id,p.selected_action,p.tick AS policy_tick,c.id AS commitment_id,
               c.updated_tick,c.status,c.outcome,m.id AS memory_id,
               m.created_tick,m.source,m.source_event_id,m.text,
               origin.text AS origin,proof.value AS proof,report.value AS report
        FROM policy_decisions p JOIN commitments c
          ON c.source='telos:native:tower:'||p.id
        JOIN meta proof ON proof.key='small-tower:native-verified-outcome:'||p.id
        JOIN meta report ON report.key='telos:tower-outcome:'||p.id
        JOIN memories m ON m.id=json_extract(proof.value,'$.memory_id')
        JOIN memories origin ON origin.id=json_extract(p.state_pressure_json,'$.observation_memory_id')
        WHERE p.trigger='native_situated_source_choice' AND c.status IN ('kept','broken')
    """)
    by_id = {r["id"]: r for r in completed}
    prefix = "virtual-world:small-tower:" + epoch + ":"
    authentic = []
    for event in provider.snapshot()["events"]:
        if event["kind"] not in ("completed", "action_failed") or not event["policyRef"]:
            continue
        r = by_id[event["policyRef"]]
        receipt = provider.event_receipt(event)
        proof, report = json.loads(r["proof"]), json.loads(r["report"])
        success = event["kind"] == "completed"
        assert provider.verify_receipt(receipt)
        assert r["source"] == prefix + receipt.kind + ":" + receipt.event_id
        verify_outcome_account(db, r["id"], event, receipt, r, r["memory_id"])
        assert proof["source_sha256"] == event["sha256"]
        assert proof["event_id"] == receipt.event_id and proof["memory_id"] == r["memory_id"]
        assert proof["status"] == r["status"] == ("kept" if success else "broken")
        assert report["origin_policy_id"] == r["id"] and report["status"] == r["status"]
        assert report["source_event_id"] == r["source_event_id"]
        assert report["source_memory_id"] == r["memory_id"]
        assert report["commitment_id"] == r["commitment_id"]
        assert proof["operation"] == event["operation"]
        assert r["updated_tick"] == r["created_tick"]
        authentic.append((event, r, success))
    assert len(authentic) == len(by_id)
    dev_nonzero = proc_nonzero = 0
    comparisons = supply_applied = 0
    for policy in policies:
        audit = json.loads(policy["state_pressure_json"])
        offers = audit["offer_appraisals"]
        keys = list(offers)
        prior = [item for item in authentic if item[1]["created_tick"] < policy["tick"]]
        ranked = sorted(prior, key=lambda item: (item[1]["updated_tick"], item[1]["commitment_id"]),
                        reverse=True)[:64]
        ranked_ids = {item[1]["id"] for item in ranked}
        current_room = room(policy["observation"])
        source_history = []
        repeated = None
        for event, r, success in reversed(prior):
            action = r["selected_action"]
            if r["id"] not in ranked_ids or action.startswith("move_") or room(r["origin"]) != current_room:
                continue
            source_history.append((action, success, r["memory_id"], r["source"]))
            if event is prior[-1][0] and success and r["origin"] == policy["observation"]:
                repeated = action
        dev, dev_ids = developmental(source_history, keys, repeated_unchanged=repeated)
        episodes = [
            dict(action=r["selected_action"], success=success,
                 room=None if r["selected_action"].startswith("move_") else room(r["origin"]),
                 memory_id=r["memory_id"], source=r["source"])
            for _, r, success in prior
        ]
        proc, proc_ids = procedural(episodes, current_room, keys)
        totals = json.loads(policy["action_scores_json"])
        candidate_ids = set(json.loads(policy["candidate_record_ids_json"]))
        selected_ids = set(json.loads(policy["selected_record_ids_json"]))
        supply_applied += verify_supply_provenance(db, policy, audit, candidate_ids, selected_ids, epoch)
        for key, item in offers.items():
            assert abs(item["developmental_pressure"]-dev[key]) < 1e-13, (policy["id"], key, item, dev)
            assert abs(item["procedural_pressure"]-proc[key]) < 1e-13, (policy["id"], key, item, proc)
            assert item["developmental_memory_ids"] == dev_ids[key]
            assert item["procedural_memory_ids"] == proc_ids[key]
            used = set(dev_ids[key]) | set(proc_ids[key])
            assert used <= candidate_ids
            if key == policy["selected_action"]:
                assert used <= selected_ids
            # Dream attention is a distinct bounded associative contribution.
            # Preserve every previous numerical and receipt check, including
            # the deterministic winner and the actual selected record set.
            attention = item["dream_attention_pressure"]
            attention_id = item["dream_attention_memory_id"]
            assert 0 <= attention <= .010000001, (policy["id"], key, attention)
            assert (attention_id is None) == (attention == 0)
            if attention_id is not None:
                assert attention_id in candidate_ids
                assert attention_id in item["state_pressure"]["source_ids"]["history"]
                if key == policy["selected_action"]:
                    assert attention_id in selected_ids
                cue, = rows(db, "SELECT text,external,evidence_class,created_tick,tags_json FROM memories WHERE id=?", (attention_id,))
                assert cue["external"] == 0 and cue["evidence_class"] == "lived_runtime_memory"
                assert cue["created_tick"] <= policy["tick"]
                import re
                stop = set("the and that this with from into have has for are was were not but you your our their they its can may will would should about than then".split())
                def terms(text):
                    return set(re.findall(r"[a-z0-9']{3,}", text.lower())) - stop
                assert (terms(cue["text"]) | set().union(*(terms(tag) for tag in json.loads(cue["tags_json"]) if isinstance(tag,str)))) & terms(item["text"][8:]), (key, cue["text"], item["text"])
            expected_score = item["base"]+item["regulatory"]+item["specific_pressure"]+dev[key]+proc[key]+audit.get("prospective_goals", {}).get("scores", {}).get(key,0.0)+attention
            assert abs(totals[key]-expected_score) < 1e-13, (policy["id"], key, totals[key], expected_score)
            assert abs(item["final_score"]-expected_score) < 1e-13
            dev_nonzero += dev[key] != 0.
            proc_nonzero += proc[key] != 0.
            comparisons += 1
        assert policy["selected_action"] == max(sorted(keys), key=totals.get)
    print(json.dumps(dict(
        actual_native_policy_appraisal_comparisons=comparisons,
        actual_native_policies=len(policies),
        genuine_terminal_outcomes=len(authentic),
        nonzero_developmental_contributions=dev_nonzero,
        nonzero_procedural_contributions=proc_nonzero,
        applied_supply_contributions=supply_applied,
        motor_authority=False,
    )))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=pathlib.Path, required=True)
    parser.add_argument("--cc", default="gcc")
    a = parser.parse_args()
    run_kernel(a.root.resolve(), a.cc)

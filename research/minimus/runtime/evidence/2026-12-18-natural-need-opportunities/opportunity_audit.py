"""Read-only audit of baseline Tower drive opportunities, not a policy ablation."""
import argparse
import collections
import json
import math
import pathlib
import sqlite3

FAMILIES = {
    "fatigue": ({"I feel worn out", "I feel worn out and find it hard to concentrate", "I am getting tired"}, {"rest", "sleep"}),
    "hunger": ({"I am painfully hungry", "I could do with something to eat"}, {"eat", "cook"}),
    "intellectual_appetite": ({"I long for something to occupy my mind"}, {"read", "study", "inspect", "work"}),
}

def summarize(records):
    out = {f: collections.Counter() for f in FAMILIES}
    chance = []
    for tick, selected, pressure, observation in records:
        offers = json.loads(pressure)["offer_appraisals"]
        clauses = set(observation.rstrip(".").split(". "))
        for family, (cues, keys) in FAMILIES.items():
            need = bool(cues & clauses)
            offered = keys & offers.keys()
            won = selected in keys
            counter = out[family]
            counter["active"] += need
            counter["offered"] += bool(offered)
            counter["selected"] += won
            counter["active_no_direct_offer"] += need and not offered
            counter["active_offered"] += need and bool(offered)
            counter["active_selected"] += need and won
            if need:
                scored = {k: offers[k]["regulatory"] for k in sorted(offered)}
                assert all(math.isfinite(v) for v in scored.values())
                chance.append(dict(tick=tick, family=family, offered=scored, selected=selected))
    return dict(families={k:dict(v) for k,v in out.items()},active_rows=chance)

def audit(db):
    records = db.execute("""
        SELECT p.tick,p.selected_action,p.state_pressure_json,m.text
          FROM policy_decisions p
          JOIN memories m ON m.id=json_extract(p.state_pressure_json,'$.observation_memory_id')
          JOIN events e ON e.id=m.source_event_id
         WHERE p.trigger='native_situated_source_choice' AND p.tick=m.created_tick AND e.tick=m.created_tick
           AND m.kind='virtual_world_observation' AND e.kind=m.kind AND e.source=m.source
           AND m.external=0 AND e.external=0 AND m.evidence_class='lived_runtime_memory'
           AND e.evidence_class=m.evidence_class AND json_extract(e.payload_json,'$.text')=m.text
         ORDER BY p.tick,p.id
    """).fetchall()
    count, = db.execute("SELECT count(*) FROM policy_decisions WHERE trigger='native_situated_source_choice'").fetchone()
    assert count and len(records) == count
    return dict(decisions=count, **summarize(records))

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cartridge", type=pathlib.Path)
    args = p.parse_args()
    with sqlite3.connect(args.cartridge.resolve().as_uri()+"?mode=ro", uri=True) as db:
        print(json.dumps(audit(db), sort_keys=True, indent=2))

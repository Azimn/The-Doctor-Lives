"""Link prospective candidate opportunities to genuine native decisions.

Absence of a persisted candidate is not proof that any particular early
eligibility filter rejected it. This audit does not reimplement Noesis.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3


def report(states, origins):
    candidates = []
    i = 0
    open_history = {}
    for i, (pid, tick, action, raw) in enumerate(states, 1):
        parsed = json.loads(raw)
        telos = parsed["prospective_goals"]
        active = telos["active_ids"]
        assert len(set(active)) == len(active) <= 3
        assert set(telos["deferred_owned_goals"]) <= set(active)
        offers = parsed["offer_appraisals"]
        for move, spec in telos["candidates"].items():
            assert move == "move_" + spec["room"] and move in offers
            compound = action == move and not telos["links"][action]
            origin = "telos_prospective_" + pid
            actual = origins.get(origin) if compound else None
            if compound:
                assert actual and actual["choice"] == move
                assert actual["target"] == spec["target"]
                assert actual["prior_policy_id"] == spec["prior_policy_id"]
                assert actual["prior_memory_id"] == spec["prior_memory_id"]
                open_history[origin] = i
            candidates.append(dict(cycle=i, tick=tick, candidate=move, target=spec["target"],
                                   prior_policy_id=spec["prior_policy_id"],
                                   prior_memory_id=spec["prior_memory_id"], winner=action,
                                   score=offers[move]["final_score"],
                                   winner_score=offers[action]["final_score"],
                                   originated=compound))
    assert len(open_history) == len(origins), (open_history, origins)
    return dict(decisions=i, candidate_offers=len(candidates),
                cycles_with_candidate=len({c["cycle"] for c in candidates}),
                goal_origins=len(origins), goal_status=dict(Counter(o["status"] for o in origins.values())),
                first_candidate_cycle=candidates[0]["cycle"] if candidates else None,
                first_origin_cycle=min(open_history.values(), default=None),
                candidates=candidates)


def audit(db):
    states = db.execute(
        "SELECT id,tick,selected_action,state_pressure_json FROM policy_decisions "
        "WHERE trigger='native_situated_source_choice' ORDER BY tick,id").fetchall()
    assert states, "No native decisions"
    origins = {}
    for cid, status, raw, choice in db.execute(
        "SELECT c.id,c.status,g.value,p.selected_action FROM commitments c "
        "JOIN meta g ON g.key='telos:tower-prospective:'||c.id "
        "JOIN policy_decisions p ON p.id=json_extract(g.value,'$.origin_policy_id') "
        "WHERE c.source LIKE 'telos:native:tower-prospective:%' ORDER BY c.created_tick,c.id"):
        goal = json.loads(raw)
        origins[cid] = dict(status=status, choice=choice, target=goal["target"],
                            prior_policy_id=goal["prior_policy_id"],
                            prior_memory_id=goal["prior_memory_id"])
    total = db.execute("SELECT count(*) FROM commitments WHERE source LIKE 'telos:native:tower-prospective:%'").fetchone()[0]
    assert total == len(origins), "A commitment has no matching provenance record"
    return report(states, origins)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("db", type=Path)
    args = p.parse_args()
    with sqlite3.connect(args.db.resolve().as_uri()+"?mode=ro", uri=True) as conn:
        print(json.dumps(audit(conn), indent=2))

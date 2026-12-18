"""Compare each native policy's selected action, scores, and full Telos audit."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3


def read(path):
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as conn:
        decisions = [(pid, tick, choice, json.loads(data), json.loads(scores))
                     for pid, tick, choice, data, scores in conn.execute(
                         "SELECT id,tick,selected_action,"
                         "json_extract(state_pressure_json,'$.prospective_goals'),"
                         "json_extract(state_pressure_json,'$.offer_appraisals') "
                         "FROM policy_decisions WHERE trigger='native_situated_source_choice' "
                         "ORDER BY tick,id")]
        goals = conn.execute("SELECT id,created_tick,updated_tick,description,status,outcome "
                             "FROM commitments WHERE source LIKE 'telos:native:tower-prospective:%' "
                             "ORDER BY created_tick,id").fetchall()
    return decisions, goals


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path)
    p.add_argument("candidate", type=Path)
    p.add_argument("--count", type=int, required=True)
    a = p.parse_args()
    baseline, candidate = read(a.baseline), read(a.candidate)
    assert len(baseline[0]) == len(candidate[0]) == a.count, "Incomplete trajectory"
    changed = 0
    maximum = 0.0
    for left, right in zip(baseline[0], candidate[0]):
        assert left[:3] == right[:3], ("Selected action diverged", left[:3], right[:3])
        l, r = left[3], right[3]
        for field in ("room", "active_ids", "deferred_owned_goals", "links"):
            assert l[field] == r[field], (field, left[0])
        assert l["candidates"].keys() == r["candidates"].keys()
        for key in l["candidates"]:
            for field in ("target", "room", "epoch", "prior_policy_id", "description"):
                assert l["candidates"][key][field] == r["candidates"][key][field]
        assert left[4].keys() == right[4].keys()
        for key in left[4]:
            delta = abs(left[4][key]["final_score"] - right[4][key]["final_score"])
            maximum = max(maximum, delta)
            changed += delta > 0
    assert baseline[1] and baseline[1] == candidate[1], "Prospective lifecycle rows diverged"
    exact = json.dumps(candidate, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    print(json.dumps(dict(decisions=len(candidate[0]), same_actions_and_goal_rows=True,
                          differing_offer_scores=changed, maximum_absolute_score_delta=maximum,
                          goals=candidate[1], candidate_projection_sha256=hashlib.sha256(exact.encode()).hexdigest())))

"""Extract reproducible choice/goal evidence without publishing native stores."""
import argparse
import json
from pathlib import Path
import sqlite3


def lane(directory):
    uri = (directory / "native.sqlite3").resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as con:
        rows = con.execute(
            "SELECT tick,selected_action,state_pressure_json FROM policy_decisions "
            "WHERE trigger='native_situated_source_choice' ORDER BY tick,id"
        )
        decisions = []
        for tick, action, details in rows:
            audit = json.loads(details)
            choices = audit["offer_appraisals"]
            goals = audit.get("prospective_goals") or {}
            decisions.append(dict(
                tick=tick, action=action, available=sorted(choices),
                candidate_count=len(goals.get("candidates") or {}),
                active_count=len(goals.get("active_ids") or []),
                deferred_count=len(goals.get("deferred_owned_goals") or []),
                winning_telos_score=(goals.get("scores") or {}).get(action, 0),
            ))
        statuses = dict(con.execute(
            "SELECT status,count(*) FROM commitments WHERE "
            "source LIKE 'telos:native:tower-prospective:%' GROUP BY status"
        ))
    return dict(decisions=decisions, goal_status_counts=statuses)


def compare(control, enabled):
    a, b = control["decisions"], enabled["decisions"]
    n = min(len(a), len(b))
    # After the first differing action the two trajectories can have different
    # inputs. Do not call later ordinal differences matched counterfactuals.
    first = next((i + 1 for i in range(n) if a[i]["action"] != b[i]["action"]), None)
    first_offer_difference = next((i + 1 for i in range(n)
                                   if a[i]["available"] != b[i]["available"]), None)
    return dict(control=control, enabled=enabled, comparable_ordinals=n,
                first_differing_offer_ordinal=first_offer_difference,
                first_differing_action_ordinal=first,
                first_candidate_ordinal=next((i + 1 for i, d in enumerate(b)
                                              if d["candidate_count"]), None))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("control", type=Path)
    parser.add_argument("enabled", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(lane(args.control), lane(args.enabled)), indent=2))

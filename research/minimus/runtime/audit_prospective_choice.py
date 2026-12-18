"""Read-only sensitivity of native Tower choices to persisted prospective scoring.

This is a single-decision arithmetic counterfactual, not a replay: other
pressures stay fixed, including any separate commitment-related terms.
"""
import argparse
import json
import math
from pathlib import Path
import sqlite3


def inspect(rows):
    influenced, flips, ambiguous, count = [], [], [], 0
    for tick, action, raw, score_json in rows:
        count += 1
        audit = json.loads(raw)
        goals, offers = audit["prospective_goals"], audit["offer_appraisals"]
        delta = goals["scores"]
        scores = json.loads(score_json)
        assert set(scores) == set(offers)
        assert set(delta) == set(offers) and action in offers
        assert all(0 <= value <= .065 for value in delta.values())
        without = {}
        for key, offer in offers.items():
            assert math.isclose(scores[key], offer["final_score"],
                                abs_tol=1e-12, rel_tol=1e-12), (tick, key)
            base = (offer["base"] + offer["regulatory"] + offer["specific_pressure"]
                    + offer["developmental_pressure"] + offer["procedural_pressure"])
            dream = offer["dream_attention_pressure"]
            assert math.isclose(base + delta[key] + dream, offer["final_score"],
                                abs_tol=1e-12, rel_tol=1e-12), (tick, key)
            without[key] = base + dream
        assert offers[action]["final_score"] >= max(
            offer["final_score"] for offer in offers.values()) - 1e-12
        if not any(delta.values()):
            continue
        influenced.append(tick)
        best_other = min((key for key in without if key != action),
                         key=lambda key: (-without[key], key), default=None)
        if best_other is None:
            continue
        gap = without[best_other] - without[action]
        if abs(gap) <= 1e-12:
            ambiguous.append(tick)
        if gap > 1e-12:
            flips.append(dict(tick=tick, selected=action, alternative=best_other,
                              observed_margin=offers[action]["final_score"] -
                              offers[best_other]["final_score"],
                              margin_without_prospective=gap,
                              selected_pressure=delta[action],
                              alternative_pressure=delta[best_other]))
    assert count, "No native decisions"
    return dict(decisions=count, nonzero_prospective_ticks=influenced,
                arithmetic_winner_changes=flips, ambiguous_ticks=ambiguous,
                actual_lesion_executed=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db", type=Path)
    args = parser.parse_args()
    with sqlite3.connect(args.db.resolve().as_uri() + "?mode=ro", uri=True) as db:
        report = inspect(db.execute(
            "SELECT tick, selected_action, state_pressure_json, action_scores_json FROM policy_decisions "
            "WHERE trigger='native_situated_source_choice' ORDER BY tick,id"))
    print(json.dumps(report, indent=2))

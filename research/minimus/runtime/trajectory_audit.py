"""Read-only diagnostics for autonomous native situated action repetition.

No scoring changes, fixtures, thresholds, or new cognitive authority.
The audit describes the candidate offers already persisted by Noesis.
"""
import collections
import json
import math


def summarize_choices(choices):
    counts = collections.Counter(choices)
    longest = run = 0
    previous = None
    for choice in choices:
        run = run + 1 if choice == previous else 1
        longest = max(longest, run)
        previous = choice
    alternating = longest_alternating = 0
    for index, choice in enumerate(choices):
        if index and choice != choices[index - 1]:
            alternating = alternating + 1 if (
                index >= 2 and choice == choices[index - 2]
            ) else 2
        else:
            alternating = 1
        longest_alternating = max(longest_alternating, alternating)
    return dict(
        cycles=len(choices), action_counts=dict(sorted(counts.items())),
        distinct_actions=len(counts),
        most_selected_share=max(counts.values(), default=0) / max(1, len(choices)),
        longest_identical_run=longest,
        longest_two_action_alternation=longest_alternating,
    )


def audit_trajectory(decisions, choices):
    """Check recorded offer custody and expose competing scores, not hidden world state.

    Each decision uses the existing persisted action_scores_json and
    state_pressure_json offer_appraisals. A single available offer is
    distinguished from a behavioral choice between feasible alternatives.
    """
    assert [d["selected_action"] for d in decisions] == choices
    details = []
    offered = collections.Counter()
    components = ("regulatory", "base", "specific_pressure",
                  "developmental_pressure", "procedural_pressure",
                  "dream_attention_pressure")
    for decision in decisions:
        scores = json.loads(decision["action_scores_json"])
        audit = json.loads(decision["state_pressure_json"])
        appraisals = audit["offer_appraisals"]
        selected = decision["selected_action"]
        assert isinstance(scores, dict) and set(scores) == set(appraisals)
        assert selected in scores and scores
        assert all(isinstance(v, (int, float)) and not isinstance(v, bool)
                   and math.isfinite(v) for v in scores.values())
        for key, score in scores.items():
            assert math.isclose(score, appraisals[key]["final_score"],
                                abs_tol=1e-12, rel_tol=1e-12)
        best = max(scores.values())
        # Serialized doubles may round distinct near-ties to equal values.
        # Check the recorded selection is a maximum without inferring a
        # tie-break violation from the JSON representation alone.
        assert math.isclose(scores[selected], best, abs_tol=1e-12, rel_tol=1e-12)
        ranked = sorted((k for k in scores if k != selected),
                        key=lambda key: (-scores[key], key))
        runner = ranked[0] if ranked else None
        offered.update(scores.keys())
        comparison = {}
        if runner is not None:
            for key in components:
                a, b = appraisals[selected].get(key), appraisals[runner].get(key)
                if isinstance(a, (int, float)) and isinstance(b, (int, float)):
                    comparison[key] = a - b
        details.append(dict(
            policy_id=decision["id"], tick=decision["tick"], selected=selected,
            available_offers=sorted(scores), selected_score=scores[selected],
            next_best=runner, next_best_score=scores[runner] if runner else None,
            winning_margin=scores[selected] - scores[runner] if runner else None,
            recorded_component_deltas=comparison,
        ))
    return dict(
        experiment="natural_life_choice_concentration",
        **summarize_choices(choices),
        offered_action_counts=dict(sorted(offered.items())),
        decisions_with_alternatives=sum(len(d["available_offers"]) > 1 for d in details),
        decisions_without_alternatives=sum(len(d["available_offers"]) == 1 for d in details),
        decisions=details,
        behavioral_qualification=False,
    )

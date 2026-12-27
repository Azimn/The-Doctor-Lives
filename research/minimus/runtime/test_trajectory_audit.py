"""Scoped controls for the read-only natural life trajectory audit."""
import json
import unittest
from trajectory_audit import audit_trajectory, summarize_choices


def decision(i, selected, scores):
    return dict(id=f"p{i}", tick=i, selected_action=selected,
                action_scores_json=json.dumps(scores),
                state_pressure_json=json.dumps({"offer_appraisals": {
                    k: {"final_score": v, "regulatory": v}
                    for k, v in scores.items()
                }}))


class TrajectoryAuditTests(unittest.TestCase):
    def test_observed_exact_head_sequence(self):
        choices = (["move_library", "move_kitchen", "eat", "move_garden"]
                   + ["walk"] * 11 + ["converse", "walk"] * 4 + ["converse"])
        s = summarize_choices(choices)
        self.assertEqual(s["cycles"], 24)
        self.assertEqual(s["distinct_actions"], 6)
        self.assertEqual(s["action_counts"]["walk"], 15)
        self.assertEqual(s["longest_identical_run"], 11)
        self.assertEqual(s["longest_two_action_alternation"], 10)
        self.assertEqual(s["most_selected_share"], 15 / 24)

    def test_empty(self):
        self.assertEqual(summarize_choices([])["cycles"], 0)

    def test_competing_and_sole_offer(self):
        decisions = [decision(1, "walk", {"walk": .4, "rest": .2}),
                     decision(2, "walk", {"walk": .1})]
        report = audit_trajectory(decisions, ["walk", "walk"])
        self.assertEqual(report["decisions_with_alternatives"], 1)
        self.assertEqual(report["decisions_without_alternatives"], 1)
        self.assertEqual(report["offered_action_counts"], {"walk": 2, "rest": 1})
        self.assertAlmostEqual(report["decisions"][0]["winning_margin"], .2)
        self.assertIsNone(report["decisions"][1]["winning_margin"])
        self.assertFalse(report["behavioral_qualification"])

    def test_equal_scores(self):
        report = audit_trajectory([decision(1, "rest", {"walk": .1, "rest": .1})],
                                  ["rest"])
        self.assertEqual(report["decisions"][0]["winning_margin"], 0)

    def test_refuses_missing_winner(self):
        with self.assertRaises(AssertionError):
            audit_trajectory([decision(1, "walk", {"rest": .1})], ["walk"])

    def test_refuses_invalid_winner(self):
        with self.assertRaises(AssertionError):
            audit_trajectory([decision(1, "walk", {"walk": .1, "rest": .2})],
                             ["walk"])

    def test_refuses_inconsistent_offer_score(self):
        d = decision(1, "walk", {"walk": .4})
        d["state_pressure_json"] = '{"offer_appraisals":{"walk":{"final_score":0.3}}}'
        with self.assertRaises(AssertionError):
            audit_trajectory([d], ["walk"])


if __name__ == "__main__":
    unittest.main()

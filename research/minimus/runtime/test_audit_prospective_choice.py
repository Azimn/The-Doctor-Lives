"""Structural controls for prospective arithmetic attribution."""
import json
import unittest

from audit_prospective_choice import inspect


def row(a, b, pressure, choice="read", inconsistent=False):
    def offer(base, delta):
        return dict(base=base, regulatory=0., specific_pressure=0.,
                    developmental_pressure=0., procedural_pressure=0.,
                    dream_attention_pressure=0., final_score=base + delta)
    audit = dict(prospective_goals={"scores": {"read": pressure, "walk": 0.}},
                 offer_appraisals={"read": offer(a, pressure), "walk": offer(b, 0.)})
    if inconsistent:
        audit["offer_appraisals"]["walk"]["final_score"] = 0.9
    return 30, choice, json.dumps(audit), json.dumps({"read": a + pressure, "walk": b})


class Audit(unittest.TestCase):
    def test_pivotal(self):
        report = inspect([row(.2, .22, .04)])
        self.assertEqual(report["arithmetic_winner_changes"][0]["alternative"], "walk")
        self.assertFalse(report["actual_lesion_executed"])

    def test_nonpivotal(self):
        report = inspect([row(.22, .2, .04)])
        self.assertEqual(report["nonzero_prospective_ticks"], [30])
        self.assertEqual(report["arithmetic_winner_changes"], [])

    def test_tie_disclosed(self):
        report = inspect([row(.2, .2, .04)])
        self.assertEqual(report["ambiguous_ticks"], [30])
        self.assertEqual(report["arithmetic_winner_changes"], [])

    def test_missing_or_corrupt(self):
        for rows in ([], [row(.2, .22, .04, inconsistent=True)],
                     [row(.2, .22, .04, choice="walk")]):
            with self.assertRaises(AssertionError):
                inspect(rows)


if __name__ == "__main__":
    unittest.main()

import json
import unittest

from audit_prospective_origin import report


def case(action):
    spec = dict(room="library", target="read", prior_policy_id="p1", prior_memory_id="m1")
    event = dict(prospective_goals=dict(active_ids=[], deferred_owned_goals={},
                                       candidates={"move_library": spec}, links={action: []}),
                 offer_appraisals={"move_library": {"final_score": 0.4}, "walk": {"final_score": 0.6}})
    owned = dict(choice=action, target="read", status="kept", prior_policy_id="p1", prior_memory_id="m1")
    return ("p2", 10, action, json.dumps(event)), {"telos_prospective_p2": owned}


class Audit(unittest.TestCase):
    def test_candidate_loses(self):
        row, _ = case("walk")
        s = report([row], {})
        self.assertEqual((s["candidate_offers"], s["goal_origins"]), (1, 0))
        self.assertEqual(s["candidates"][0]["winner"], "walk")

    def test_candidate_origin_matches(self):
        row, origins = case("move_library")
        self.assertEqual(report([row], origins)["goal_status"], {"kept": 1})

    def test_refuse_lost_origin(self):
        row, _ = case("move_library")
        with self.assertRaises(AssertionError):
            report([row], {})

    def test_refuse_wrong_source(self):
        row, origins = case("move_library")
        next(iter(origins.values()))["prior_memory_id"] = "foreign"
        with self.assertRaises(AssertionError):
            report([row], origins)


if __name__ == "__main__":
    unittest.main()

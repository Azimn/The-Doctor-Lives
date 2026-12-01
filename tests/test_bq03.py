"""Guard tests for BQ-03 evidence accounting; not behavior qualification."""
import unittest
from research.animus_br.bq03 import ARMS, CASES, SEEDS, mask_history, policy_observation, summarize

class TestBQ03(unittest.TestCase):
    def test_selective_mask_and_sham(self):
        rows = [(1., {"id":"target"}), (.5, {"id":"irrelevant"}), (.2, {"id":"other"})]
        fixture = {"target":"target", "irrelevant":"irrelevant"}
        ids = lambda r: [x[1]["id"] for x in r]
        self.assertEqual(ids(mask_history(rows, "target-lesion", fixture)), ["irrelevant", "other"])
        self.assertEqual(ids(mask_history(rows, "irrelevant-lesion", fixture)), ["target", "other"])
        sham = mask_history(rows, "sham", fixture)
        self.assertEqual(sham, rows)
        self.assertIsNot(sham[0][1], rows[0][1])
        self.assertEqual(mask_history(rows, "restore", fixture), rows)
        self.assertEqual(ids(rows), ["target", "irrelevant", "other"])

    def test_source_escape_and_invalid_scores(self):
        trace = {"source_ids":{"history":["t"]}, "families":{}}
        with self.assertRaises(ValueError):
            policy_observation({}, {"x":1.}, trace, ["t"], [])
        with self.assertRaises(ValueError):
            policy_observation({}, {"x":float("nan")}, trace, ["t"], ["t"])
        with self.assertRaises(ValueError):
            policy_observation({}, {"x":.5}, trace, ["t"], ["t"])

    def test_score_only_is_not_winner_change(self):
        rows = []
        for case, *_ in CASES:
            for seed in SEEDS:
                for arm in ARMS:
                    scores = {"a":.7,"b":.3} if arm != "target-lesion" else {"a":.6,"b":.4}
                    rows.append(dict(case=case, seed=seed, arm=arm,
                                     structural=dict(scores=scores, winning_tendency="a"),
                                     target_retrieved=True, target_used=arm!="target-lesion", live=None))
        result = summarize(rows)
        self.assertEqual(result["condition_records"], 40)
        self.assertFalse(result["behavioral_qualification"])
        self.assertTrue(all(r["target_score_changed"] and not r["target_winner_changed"]
                            for r in result["matched_groups"]))
        with self.assertRaises(ValueError):
            summarize(rows[:-1])

if __name__ == "__main__":
    unittest.main()

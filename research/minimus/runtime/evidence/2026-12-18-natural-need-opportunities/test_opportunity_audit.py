import json
import unittest
from opportunity_audit import summarize

def record(tick, selected, observation, **offers):
    return tick, selected, json.dumps({"offer_appraisals": {
        k: {"regulatory": v} for k, v in offers.items()
    }}), observation

class Opportunities(unittest.TestCase):
    def test_unavailable_is_not_declined(self):
        r = summarize([record(1,"walk","I am in my garden path. I am getting tired.",walk=0.)])
        self.assertEqual(r["families"]["fatigue"]["active_no_direct_offer"],1)
        self.assertEqual(r["families"]["fatigue"]["active_offered"],0)

    def test_available_is_not_selected(self):
        r = summarize([record(2,"walk","I am in my bedchamber. I feel worn out.",walk=0.,sleep=.20)])
        self.assertEqual(r["families"]["fatigue"]["active_offered"],1)
        self.assertEqual(r["families"]["fatigue"]["active_selected"],0)
        self.assertEqual(r["active_rows"][0]["offered"],{"sleep":.20})

    def test_reported_quote_is_not_our_cue(self):
        r = summarize([record(3,"walk","I am in my garden path. I hear Rosa say: I am painfully hungry.",walk=0.)])
        self.assertEqual(r["families"]["hunger"]["active"],0)

    def test_hunger_ownership_and_activity(self):
        r = summarize([record(4,"eat","I am in my kitchen and hearth. I am painfully hungry.",eat=.20,walk=0.)])
        self.assertEqual(r["families"]["hunger"]["active_selected"],1)
        self.assertEqual(r["families"]["fatigue"]["active_selected"],0)

if __name__ == "__main__":
    unittest.main()

"""ANIMUS recovered VoiceBox and source-bound activity cue controls."""
import json
import os
import unittest
from unittest.mock import patch
from doctor_lives.conversation_renderer import request_for
from doctor_lives.tower_regulation import discretionary_cue_adjustment


class RecoveredIntegrationTests(unittest.TestCase):
    def test_finite_repetition_does_not_override_body_or_supply_demand(self):
        pressure={"converse":.1,"eat":.2,"sleep":.16,"draw_water":.16}
        hits={"converse":4,"walk":4,"eat":8,"sleep":8,"draw_water":8,
              "move_garden":2}
        offers=set(hits)
        actual=discretionary_cue_adjustment(pressure,offers,hits)
        self.assertAlmostEqual(actual["converse"],-.0395)
        self.assertAlmostEqual(actual["walk"],-.0465)
        self.assertAlmostEqual(actual["move_garden"],-.0375)
        self.assertEqual(actual["eat"],.2)
        self.assertEqual(actual["sleep"],.16)
        self.assertEqual(actual["draw_water"],.16)
        self.assertEqual(pressure,{"converse":.1,"eat":.2,"sleep":.16,"draw_water":.16})
        self.assertEqual(discretionary_cue_adjustment(pressure,offers,{}),pressure)

    def test_voicebox_focal_distinct_from_historical_testimony(self):
        focal='I read a message from User: “I apologize.”'
        prior='I read a message from User: “You lied.”'
        feeling='I feel uneasy without quite knowing why.'
        subject="\n".join((focal,prior,feeling,focal))
        with patch.dict(os.environ,{"PRETORIUS_ANIMUS_VOICEBOX":"1"}):
            packet=request_for(subject,"qwen2.5:1.5b-instruct")
        self.assertIn("exact",packet["system"])
        self.assertNotIn("I apologize.",packet["system"])
        self.assertEqual(packet["prompt"].count("I apologize."),1)
        self.assertIn(prior,packet["prompt"])
        self.assertIn(feeling,packet["prompt"])
        self.assertIn(json.dumps({"speaker":"visitor","words":"I apologize."},ensure_ascii=False),
                      packet["prompt"])
        self.assertLess(packet["prompt"].index(prior),packet["prompt"].index("Latest visitor utterance"))
        with patch.dict(os.environ,{"PRETORIUS_ANIMUS_VOICEBOX":"0"}):
            legacy=request_for(subject,"qwen2.5:1.5b-instruct")
        self.assertNotIn("system",legacy)

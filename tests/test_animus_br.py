"""Regression and real-brain causal controls for the ANIMUS-BR research seam."""
from dataclasses import replace
from tempfile import TemporaryDirectory
import unittest

from doctor_lives.conversation_attention import conversational_bonus, focused_view, spoken_purpose
from doctor_lives.models import CognitiveView, Provenance, ViewItem
from research.animus_br.hbri import assess
from research.animus_br.returning_visitor import run


def item(key, text, *, inherited=False, tags=(), evidence="lived_runtime_memory"):
    return ViewItem(key, "fixture", text, .9, Provenance(evidence, "fixture",
                    inherited=inherited), tags)


class AttentionTests(unittest.TestCase):
    def test_focus_does_not_erase_lifetime_or_expose_explicit_private_tags(self):
        memories = (
            item("bio", "I am a philosopher of life.", inherited=True),
            item("recent", "I measured the brass balance."),
            item("secret", "I hid the brass balance.", tags=("protected",)),
            item("dream", "I dreamed of the brass balance.", evidence="dreamed_not_lived"),
            item("told", "I was told the brass balance is inaccurate.", evidence="external_statement"),
        )
        view = CognitiveView(1, ("identity",), memories, {}, (), (), (), {"challenge": .7}, 1)
        focused = focused_view(view, "Is the brass balance inaccurate?", "user")
        self.assertEqual({i.record_id for i in focused.experiences}, {"recent","told"})
        self.assertEqual(len(view.experiences), 5)
        self.assertEqual(focused.action_tendencies, view.action_tendencies)
        self.assertEqual(focused.identity, view.identity)
        self.assertEqual(focused.experiences[0].provenance.evidence_class, "external_statement")

    def test_foundation_can_still_be_relevant(self):
        self.assertLess(conversational_bonus({"text":"I am a philosopher","authored":True}, "brass balance"), 0)
        self.assertGreater(conversational_bonus({"text":"I studied philosophy","authored":True}, "philosophy"), 0)
        self.assertNotEqual(spoken_purpose("challenge"), spoken_purpose("cooperate"))

    def test_hbri_does_not_promote_structural_tests(self):
        self.assertIsNone(assess({})["aggregate"])
        self.assertEqual(assess({})["assessed_weight"], 0)
        with self.assertRaises(ValueError):
            assess({"agency":{"rating":4,"evidence":["test"],"evaluator":"automated"}})


class ReturningVisitorTests(unittest.TestCase):
    def test_real_brain_relational_controls_and_context(self):
        with TemporaryDirectory() as directory:
            result = run(directory)
        observations = {r["history"]:r for r in result["observations"]}
        self.assertEqual(len(observations), 4)
        for row in observations.values():
            self.assertEqual(row["intact"], row["restored"])
            self.assertEqual(row["intact"], row["sham"])
            self.assertEqual(row["relational_lesion"]["family_deltas"]["relationships"],
                             row["irrelevant_actor"]["family_deltas"]["relationships"])
            self.assertTrue(row["state_unchanged"])
            self.assertIn("original conclusion was mistaken", row["focused_frame"][0])
            self.assertLess(len(row["focused_frame"]), len(row["legacy_frame"]))
        good, bad = observations["trusted"], observations["unreliable"]
        self.assertGreater(good["relations"][0]["trust"], bad["relations"][0]["trust"])
        self.assertGreater(good["intact"]["family_deltas"]["relationships"]["cooperate"], 0)
        self.assertGreater(bad["intact"]["family_deltas"]["relationships"]["challenge"], 0)
        self.assertNotEqual(good["intact"]["scores"], good["relational_lesion"]["scores"])
        self.assertNotEqual(bad["intact"]["scores"], bad["relational_lesion"]["scores"])
        self.assertNotEqual(good["intact"]["scores"], good["memory_policy_lesion"]["scores"])
        self.assertNotEqual(bad["intact"]["scores"], bad["memory_policy_lesion"]["scores"])
        self.assertEqual(good["intact"]["scores"], good["irrelevant_memory_control"]["scores"])
        self.assertEqual(bad["intact"]["scores"], bad["irrelevant_memory_control"]["scores"])
        self.assertIsNone(result["hbri"]["aggregate"])

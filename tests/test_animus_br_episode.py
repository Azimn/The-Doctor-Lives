"""Research-only analogical pressure and expressive control tests."""
import json
import unittest
from doctor_lives.episodic_pressure import episode_deltas, episode_eligible
from doctor_lives.conversation_renderer import ConversationRenderer, request_for


def episode(text, **overrides):
    row = dict(text=text, source="fixture", source_event_id="evt", kind="outcome",
               evidence_class="lived_runtime_memory", autobiographical_class="lived_runtime_memory",
               confidence=1., external=False, authored=False)
    row.update(overrides)
    return row


class EpisodeTests(unittest.TestCase):
    def test_analogical_relevance_and_competing_polarity(self):
        q = "Perhaps the result was wrong."
        self.assertGreater(episode_deltas(episode("I received an accurate measurement."),q,1)["cooperate"],0)
        self.assertGreater(episode_deltas(episode("I received an incorrect measurement."),q,1)["challenge"],0)
        self.assertEqual(episode_deltas(episode("I watered the flowers."),q,1),{})
        self.assertEqual(episode_deltas(episode("I read an accurate measurement.",external=True),q,1),{})
        self.assertEqual(episode_deltas(episode("I dreamed an accurate measurement.",evidence_class="dreamed_not_lived"),q,1),{})

    def test_task_is_control_plane_not_subject_memory(self):
        seen=[]
        def transport(body, timeout):
            seen.append(json.loads(body))
            return b'{"response":"I would like to examine the evidence."}'
        subject='I read a message from User: “Are you certain?”'
        r=ConversationRenderer("qwen2.5:0.5b-instruct",transport=transport)
        self.assertEqual(r(subject),"I would like to examine the evidence.")
        packet=seen[0]
        self.assertIn("Spoken reply:",packet["prompt"])
        self.assertIn(subject,packet["prompt"])
        self.assertNotIn("state_pressure",packet["prompt"])
        with self.assertRaises(ValueError):
            request_for(subject,"http://example.org/model")

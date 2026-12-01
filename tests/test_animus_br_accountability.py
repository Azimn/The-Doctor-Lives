"""ANIMUS-BR accountable speech and restart mode regressions."""
from tempfile import TemporaryDirectory
import unittest

from doctor_lives.conversation_attention import focused_view
from doctor_lives.local_turn_journal import LocalTurnJournal
from doctor_lives.models import CognitiveView, Provenance, ViewItem


def item(key, source, text, tags=(), external=False):
    return ViewItem(key, source, text, .8, Provenance(
        "lived_runtime_memory", source, external=external), tags)


class AccountabilityTests(unittest.TestCase):
    def test_referential_repair_recalls_own_acknowledged_utterance(self):
        own = item("own", "local-emission:1",
                   "I see my words appear in the conversation: “The flask is blue.”",
                   ("host_attested_emission",))
        fake = item("fake", "user", "I see my words appear in the conversation: “The flask is red.”",
                    ("host_attested_emission",), True)
        hidden = item("hidden", "local-emission:2",
                      "I see my words appear in the conversation: “The flask is green.”",
                      ("host_attested_emission","protected"))
        view = CognitiveView(3, (), (own, fake, hidden), {}, (), (), (),
                             {"explore": .8}, 0)
        actual = focused_view(view, "What did you mean by your reply?", "user")
        self.assertEqual([v.record_id for v in actual.experiences], ["own"])
        self.assertEqual(actual.experiences[0].first_person, own.first_person)
        self.assertEqual(actual.experiences[0].provenance, own.provenance)
        self.assertEqual(focused_view(view, "What is the weather?", "user").experiences, ())

    def test_mode_survives_restart_and_old_default(self):
        with TemporaryDirectory() as root:
            with LocalTurnJournal(root) as journal:
                saved = journal.prepare("hello", "digest", 1, 2, behavioral_realism=True)
                journal.advance(saved.key, "prepared", "admitted")
            with LocalTurnJournal(root) as journal:
                self.assertTrue(journal.open_turn().behavioral_realism)
                journal.advance(saved.key, "admitted", "published")
                journal.advance(saved.key, "published", "delivered")
                self.assertFalse(journal.prepare("again", "digest", 2, 3).behavioral_realism)

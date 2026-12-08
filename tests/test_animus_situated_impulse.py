"""ANIMUS situated-impulse regression and presentation-path controls."""
from dataclasses import replace
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from doctor_lives.cognition import PretoriusBrain
from doctor_lives.conversation_attention import grounded_spoken_purpose, spoken_purpose
from doctor_lives.models import CognitiveView, Provenance, ViewItem


def quote(text, speaker="User"):
    return f"I read a message from {speaker}: “{text}”"


def testimony(key, text, speaker="User", tags=(), evidence="external_statement"):
    source = "local-conversation:" + key
    return ViewItem(key, source, quote(text, speaker), .8,
                    Provenance(evidence, source, external=True), tags)


def receipt(key="receipt", *, external=False, tags=("host_attested_emission",)):
    source = "local-emission:" + key
    return ViewItem(key, source,
                    "I see my words appear in the conversation: “The bench is safe.”",
                    .8, Provenance("self_observed_expression", source, external=external),
                    tags)


class SituatedImpulseTests(TestCase):
    def setUp(self):
        self.query = quote("The bench is dangerous.")
        self.memory = testimony("prior", "The bench is safe.")
        self.other = testimony("other", "The folio is safe.")

    def impulse(self, action, *items, query=None, peer="user"):
        return grounded_spoken_purpose(action, query or self.query, peer, items)

    def test_memory_withheld_restored_and_sham(self):
        baseline = self.impulse("explore")
        intact = self.impulse("explore", self.memory)
        self.assertNotEqual(intact, baseline)
        self.assertEqual(intact[1], ("prior",))
        self.assertEqual(self.impulse("explore", self.other), baseline)
        self.assertEqual(self.impulse("explore", self.memory, self.other), intact)
        self.assertEqual(self.impulse("explore", self.memory), intact)
        self.assertIn("whether", intact[0])
        self.assertNotIn("dangerous", intact[0])

    def test_existing_policy_still_selects_the_impulse(self):
        challenge = self.impulse("challenge", self.memory)
        cooperate = self.impulse("cooperate", self.memory)
        self.assertNotEqual(challenge[0], cooperate[0])
        self.assertEqual(challenge[1], cooperate[1])
        for action in ("avoid", "conceal", "persist", "create"):
            self.assertEqual(self.impulse(action, self.memory), (spoken_purpose(action), ()))

    def test_no_cross_speaker_or_ambiguous_attribution(self):
        for prior in (
            testimony("wrong-peer", "The bench is safe.", speaker="Henry"),
            testimony("same", "The bench is dangerous."),
            testimony("uncertain", "The bench might be safe."),
            testimony("compound", "The bench is safe and the lamp is broken."),
            testimony("dream", "The bench is safe.", evidence="dreamed_not_lived"),
            testimony("secret", "The bench is safe.", tags=("protected",)),
            testimony("withheld", "The bench is safe.", tags=("content_withheld",)),
        ):
            with self.subTest(prior=prior.record_id):
                self.assertEqual(self.impulse("challenge", prior),
                                 (spoken_purpose("challenge"), ()))
        self.assertEqual(self.impulse("challenge", self.memory, peer="henry"),
                         (spoken_purpose("challenge"), ()))

    def test_question_is_not_a_reversed_belief(self):
        self.assertEqual(self.impulse("explore", self.memory,
                         query=quote("Is the bench dangerous?")),
                         (spoken_purpose("explore"), ()))

    def test_repair_requires_host_acknowledged_expression(self):
        query = quote("What did you mean by your reply?")
        self.assertEqual(self.impulse("cooperate", receipt(), query=query),
                         ("clarify what I meant by my earlier words", ("receipt",)))
        for invalid in (receipt(external=True), receipt(tags=()),
                        receipt(tags=("host_attested_emission", "protected"))):
            self.assertEqual(self.impulse("cooperate", invalid, query=query),
                             (spoken_purpose("cooperate"), ()))
        self.assertEqual(self.impulse("conceal", receipt(), query=query),
                         (spoken_purpose("conceal"), ()))

    def test_render_request_uses_grounded_impulse_without_changing_state(self):
        view = CognitiveView(1, (), (self.memory,), {}, (), (), (), {"explore": .8}, 0)
        with TemporaryDirectory() as root:
            brain = PretoriusBrain(root)
            view = replace(view, tick=brain.store.tick)
            before = (brain.store.digest(), brain.neural.tick)
            with patch.object(brain, "cognitive_view", return_value=view):
                intact = brain.render_request("The bench is dangerous.", behavioral_realism=True)
                legacy = brain.render_request("The bench is dangerous.")
            with patch.object(brain, "cognitive_view", return_value=replace(view, experiences=())):
                lesion = brain.render_request("The bench is dangerous.", behavioral_realism=True)
            self.assertEqual(before, (brain.store.digest(), brain.neural.tick))
            def body(request):
                return "\n".join(request.first_person_context)
            self.assertIn("whether their view has changed", body(intact))
            self.assertNotIn("whether their view has changed", body(lesion))
            self.assertNotIn("whether their view has changed", body(legacy))
            self.assertIn(self.memory.first_person, body(intact))
            self.assertNotIn("action:explore", body(intact))

"""Source-representation and withheld-content regressions for ANIMUS only."""
from dataclasses import replace
from tempfile import TemporaryDirectory
import unittest

from doctor_lives.chassis import PretoriusBrainPort
from doctor_lives.conversation_attention import focused_view
from doctor_lives.models import CognitiveView, Provenance, ViewItem
from doctor_lives.semantic_discourse import resolve_discourse
from doctor_lives.semantic_grounding import from_view_item
from research.animus_br.returning_visitor import config


def view(items):
    return CognitiveView(1, (), tuple(items), {}, (), (), (), {"explore": .1}, 0)


def query(text):
    return f'I read a message from User: “{text}”'


class ConversationProvenanceTests(unittest.TestCase):
    def test_actual_local_ingress_recalls_testimony_not_lived_proposition(self):
        with TemporaryDirectory() as root:
            port = PretoriusBrainPort(root, neural_config=config())
            receipt = port.ingest({"channel": "user", "actor": "User",
                                   "source": "local-conversation:fixture-1",
                                   "text": "The flask is cold."})
            port.brain.save()
            port = PretoriusBrainPort(root)
            brain = port.brain
            row = next(r for r in brain.store.memories_with_classification()
                       if r["id"] == receipt["memory_id"])
            item = brain._view_item(.8, row)
            before = (brain.store.digest(), brain.store.tick, brain.neural.tick)
            self.assertFalse(item.provenance.external)
            self.assertEqual(item.provenance.evidence_class, "lived_runtime_memory")
            parsed = from_view_item(item)
            self.assertIsNotNone(parsed)
            self.assertEqual(parsed.evidence_kind, "testimony")
            self.assertEqual(parsed.speaker, "User")
            self.assertEqual(parsed.source_id, receipt["memory_id"])
            self.assertEqual(parsed.proposition.subject, "flask")
            discourse = resolve_discourse(query("Is it safe?"), "user", [item])
            self.assertEqual(discourse.resolution, "unique_working_set_hypothesis")
            self.assertEqual(discourse.interpretation.speech_act, "question")
            self.assertEqual(discourse.antecedent_ids, (item.record_id,))
            self.assertEqual(focused_view(view([item]), query("Is it safe?"), "user").experiences,
                             (item,))
            self.assertEqual((brain.store.digest(), brain.store.tick, brain.neural.tick), before)

    def test_operator_and_local_representation_are_both_testimony(self):
        text = query("The flask is cold.")
        for source, external, kind in (
            ("operator:conversation", True, "external_statement"),
            ("local-conversation:legacy", True, "external_statement"),
            ("local-conversation:live", False, "lived_runtime_memory"),
        ):
            with self.subTest(source=source):
                item = ViewItem("m", source, text, .8,
                                Provenance(kind, source, external=external), ())
                parsed = from_view_item(item)
                self.assertEqual(parsed.evidence_kind, "testimony")
                self.assertEqual(parsed.proposition.subject, "flask")
                for invalid in (
                    replace(item, source="world:unrelated"),
                    replace(item, provenance=replace(item.provenance, inherited=True)),
                    replace(item, tags=("content_withheld",)),
                ):
                    self.assertIsNone(from_view_item(invalid))

    def test_withheld_content_excluded_before_lexical_or_embedding_selection(self):
        visible = ViewItem("visible", "world:public", "I inspected the brass flask.", .8,
                           Provenance("lived_runtime_memory", "world:public"), ())
        withheld = replace(visible, record_id="hidden",
                           first_person="I hid the brass flask behind the panel.",
                           tags=("CONTENT_WITHHELD",))
        class Embeddings:
            def embed_many(self, texts):
                self.texts = tuple(texts)
                return [[1., 0.] for _ in texts]
        emb = Embeddings()
        original = view([visible, withheld])
        for encoder in (None, emb):
            with self.subTest(encoder=encoder):
                actual = focused_view(original, query("Where is the brass flask?"),
                                      "user", embeddings=encoder)
                self.assertEqual(actual.experiences, (visible,))
                self.assertEqual(original.experiences, (visible, withheld))
        self.assertNotIn(withheld.first_person, emb.texts)

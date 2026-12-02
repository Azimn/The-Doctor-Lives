import unittest
from doctor_lives.semantic_grounding import interpret, compare, embedding_relevance
from doctor_lives.semantic_retrieval import RetrievalEmbeddings
from doctor_lives.models import ViewItem, Provenance


def u(text,speaker="User"):
    return interpret(text,speaker=speaker,source_id="fixture")


class SemanticEventTests(unittest.TestCase):
    def test_roles_voice_polarity_and_modality(self):
        a=u("Henry repaired the handle.")
        b=u("The handle was mended by Henry.")
        self.assertEqual(a.proposition.subject,"henry")
        self.assertEqual(a.proposition.predicate,"repair")
        self.assertEqual(a.proposition.object,"handle")
        self.assertEqual(compare(a,b),"agreement")
        self.assertEqual(compare(a,u("Henry did not repair the handle.")),"conflict")
        self.assertEqual(compare(a,u("The handle was repaired by Elizabeth.")),"different")
        self.assertEqual(compare(a,u("Henry might repair the handle.")),"different")
        self.assertEqual(compare(u("Henry repairs the handle."),u("Henry might repair the handle.")),"uncertain")

    def test_ownership_and_direction_are_preserved(self):
        a=u("I repaired your gauge.")
        self.assertEqual(a.proposition.subject,"User")
        self.assertEqual(a.proposition.object,"pretorius:gauge")
        self.assertEqual(compare(a,u("You repaired my gauge.")),"different")
        self.assertEqual(u("Henry believes Elizabeth repaired the gauge.").attitude_owner,"henry")
        self.assertIsNone(u("Henry repaired it.").proposition)
        self.assertIsNone(u("Henry repaired the gauge after Elizabeth left.").proposition)
        self.assertIsNone(u("The gauge was repaired by someone.").proposition)

    def test_retrieval_roles_preserve_canonical_text_and_exclude_design(self):
        class Backend:
            def embed_many(self,texts):
                self.texts=texts
                return [[1.,0.] for _ in texts]
        b=Backend()
        a=ViewItem("a","local-conversation:a","I read a message from User: “The flask is cold.”",
                   .8,Provenance("external_statement","local-conversation:a",external=True),())
        d=ViewItem("d","design","I am a private design description.",.8,
                   Provenance("reference","design",material_category="design_material"),())
        scores=embedding_relevance("I read a message from User: “Is the flask cold?”",
                                   [a,d],RetrievalEmbeddings(b,prefixed=True))
        self.assertEqual(scores,{"a":1.})
        self.assertEqual(b.texts,["search_query: Is the flask cold?","search_document: The flask is cold."])
        self.assertIn("I read a message",a.first_person)

import unittest
from doctor_lives.semantic_grounding import interpret, compare, embedding_relevance
from doctor_lives.conversation_attention import focused_view
from doctor_lives.models import CognitiveView, Provenance, ViewItem


def utter(text, speaker="User"):
    return interpret(text,speaker=speaker,source_id="test")


def item(key,text,external=False,tags=()):
    return ViewItem(key,"local-conversation:"+key if external else "world:test",
                    text,.8,Provenance("external_statement" if external else
                    "lived_runtime_memory","fixture",external=external),tags)


class SemanticGroundingTests(unittest.TestCase):
    def test_equivalence_contradiction_and_uncertainty(self):
        a=utter("The measurement is accurate.")
        self.assertEqual(compare(a,utter("The measurement is correct.")),"agreement")
        self.assertEqual(compare(a,utter("The measurement is erroneous.")),"conflict")
        self.assertEqual(compare(a,utter("The measurement is not correct.")),"conflict")
        self.assertEqual(compare(a,utter("The measurement might be correct.")),"uncertain")
        self.assertEqual(compare(a,utter("The measurement was correct.")),"different")
        self.assertEqual(compare(a,utter("The sample is correct.")),"different")

    def test_speaker_scope_not_a_belief_write(self):
        a=utter("I believe your conclusion is wrong.")
        self.assertEqual(a.attitude_owner,"User")
        self.assertEqual(a.proposition.subject,"pretorius:conclusion")
        self.assertEqual(a.evidence_kind,"testimony")
        b=interpret("My conclusion is correct.",speaker="pretorius",
                    source_id="speech",evidence_kind="acknowledged_speech")
        self.assertEqual(compare(a,b),"cross_source_conflict")
        self.assertEqual(utter("I think she is wrong.").unresolved,("referent",))
        self.assertIsNone(utter("If the flask is cold, it is safe.").proposition)
        self.assertIsNone(utter("The flask is not always safe.").proposition)

    def test_focus_preserves_provenance(self):
        old=item("old","I read a message from User: “The measurement is accurate.”",True)
        hidden=item("hidden","I read a message from User: “The measurement is wrong.”",True,("confidential",))
        view=CognitiveView(1,(),(old,hidden),{},(),(),(),{"explore":.1},0)
        result=focused_view(view,"I read a message from User: “The measurement is mistaken.”","user")
        self.assertEqual(result.experiences,(old,))
        self.assertIs(result.experiences[0].provenance,old.provenance)

    def test_embedding_adapter_cannot_see_protected_rows(self):
        class Embeddings:
            def embed_many(self,texts):
                self.texts=texts
                return [[1.,0.] for _ in texts]
        e=Embeddings()
        public=item("public","I saw the rain.")
        private=item("private","I saw a secret.",tags=("protected",))
        self.assertEqual(embedding_relevance("Weather", [public,private],e),{"public":1.})
        self.assertNotIn(private.first_person,e.texts)

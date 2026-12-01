import unittest
from doctor_lives.semantic_discourse import resolve_discourse, interpret_question
from doctor_lives.conversation_attention import focused_view
from doctor_lives.models import CognitiveView, Provenance, ViewItem


def item(key, speaker, statement, tags=()):
    return ViewItem(key,"local-conversation:"+key,
                    f"I read a message from {speaker}: “{statement}”",
                    .8,Provenance("external_statement","fixture",external=True),tags)


def query(text):
    return f"I read a message from User: “{text}”"


class DiscourseTests(unittest.TestCase):
    def test_inverted_question_does_not_assert(self):
        a=interpret_question("Is the flask not safe?",speaker="User",source_id="q")
        self.assertEqual(a.speech_act,"question")
        self.assertEqual(a.literal,"Is the flask not safe?")
        self.assertEqual(a.proposition.subject,"flask")
        self.assertFalse(a.proposition.polarity)

    def test_unique_antecedent_never_becomes_fact(self):
        prior=item("p","User","The flask is cold.")
        d=resolve_discourse(query("Is it safe?"),"user",[prior])
        self.assertEqual(d.antecedent_ids,("p",))
        self.assertEqual(d.interpretation.proposition.subject,"flask")
        self.assertEqual(d.interpretation.speech_act,"question")
        self.assertEqual(d.interpretation.literal,"Is it safe?")
        self.assertEqual(d.interpretation.evidence_kind,"testimony")
        view=CognitiveView(1,(),(prior,),{},(),(),(),{"explore":.1},0)
        result=focused_view(view,query("Is it safe?"),"user")
        self.assertEqual(result.experiences,(prior,))

    def test_ambiguity_other_speaker_protected_and_time(self):
        a=item("a","User","The flask is cold.")
        b=item("b","User","The jar is empty.")
        self.assertEqual(resolve_discourse(query("It is safe."),"user",[a,b]).resolution,"ambiguous")
        self.assertEqual(resolve_discourse(query("It is safe."),"user",[item("c","Henry","The flask is cold.")]).resolution,"no_antecedent")
        self.assertEqual(resolve_discourse(query("It is safe."),"user",[item("d","User","The flask is cold.",("protected",))]).resolution,"no_antecedent")
        self.assertEqual(resolve_discourse(query("It is safe."),"Henry",[a]).resolution,"unbound")
        self.assertEqual(resolve_discourse(query("The flask is safe now."),"user",[a]).resolution,"unanchored_time")

    def test_compound_and_unsupported_questions_abstain(self):
        a=item("a","User","The flask is cold.")
        d=resolve_discourse(query("Is it safe if I heat it?"),"user",[a])
        self.assertIsNone(d.interpretation.proposition)
        self.assertNotEqual(d.resolution,"unique_working_set_hypothesis")

import unittest
import json

from doctor_lives.voice_style import learn_profile, encode_profile
from doctor_lives.voicebox import request_for, INSTRUCTION


def corpus(speaker, lines):
    return [{"speaker_id": speaker, "origin": "authored_dialogue",
             "approved_for_style": True, "text": line} for line in lines]


class VoiceStyleTests(unittest.TestCase):
    def setUp(self):
        self.reference = corpus("neutral", ["The result is interesting. We can look again.",
                                             "The problem is difficult. We can discuss it."])
        self.a = corpus("a", ["Rather peculiar, indeed. What evidence have we?",
                              "Rather peculiar, indeed. I shall examine it."])
        self.b = corpus("b", ["No kidding! That's wild. Let's go.",
                              "No kidding! That's wild. Let's try again."])

    def test_individual_profiles_and_determinism(self):
        a = learn_profile("a", self.a, "neutral", self.reference)
        b = learn_profile("b", self.b, "neutral", self.reference)
        self.assertIn("rather peculiar", a["phrasing"])
        self.assertIn("no kidding", b["phrasing"])
        self.assertNotIn("no kidding", a["phrasing"])
        self.assertNotEqual(a["contractions_per_1000_words"], b["contractions_per_1000_words"])
        self.assertEqual(encode_profile(a,"a"), encode_profile(
            learn_profile("a",list(reversed(self.a)),"neutral",self.reference),"a"))
        self.assertLessEqual(len(encode_profile(a,"a").encode()),4096)

    def test_contractions_and_possessives(self):
        from doctor_lives.voice_style import _counts
        examples = (
            ("That's wild. Let's go.", 2),
            ("That’s wild. Let’s go.", 2),
            ("The scientist's ledger is open.", 0),
            ("The scientist’s ledger is open.", 0),
            ("It’s ready; he's here; we’re waiting.", 3),
            ("I don't know. I've tried. I'll return.", 3),
            ("I cannot say. The ledger is closed.", 0),
        )
        for text, expected in examples:
            with self.subTest(text=text):
                self.assertEqual(_counts(corpus("a", [text]), "a")[2][3], expected)

    def test_reject_unapproved_or_wrong_speaker(self):
        for row in (dict(self.a[0],approved_for_style=False),
                    dict(self.a[0],speaker_id="b"),
                    dict(self.a[0],origin="raw_model_output")):
            with self.assertRaises(ValueError):
                learn_profile("a",[row],"neutral",self.reference)

    def test_shared_renderer_and_profile_isolation(self):
        a = learn_profile("a", self.a, "neutral", self.reference)
        b = learn_profile("b", self.b, "neutral", self.reference)
        packet_a = request_for("I see a specimen.", "qwen3:8b",
                               voice_id="a", identity="First speaker", style_profile=a)
        packet_b = request_for("I see a specimen.", "qwen3:8b",
                               voice_id="b", identity="Second speaker", style_profile=b)
        self.assertEqual(packet_a["system"],packet_b["system"])
        self.assertNotIn("Pretorius", INSTRUCTION)
        self.assertIn("rather peculiar",packet_a["prompt"])
        self.assertNotIn("rather peculiar",packet_b["prompt"])
        with self.assertRaises(ValueError):
            request_for("I see a specimen.","qwen3:8b",voice_id="b",style_profile=a)
        self.assertEqual(json.loads(encode_profile(a,"a")),a)


if __name__=="__main__":
    unittest.main()

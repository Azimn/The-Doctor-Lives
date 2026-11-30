import unittest
from doctor_lives.first_person_governance import admissible_output, govern_renderer, first_person_line

class FirstPersonTests(unittest.TestCase):
    def test_original_governor_direct_stance(self):
        for text in ("Pretorius, I need rest.", "I recognize that Pretorius wants tea.",
                     "Pretorius is tired.", "I want Pretorius to rest.",
                     "I am an AI language model.", "I see state_pressure=0.2."):
            with self.subTest(text=text):
                self.assertFalse(admissible_output(text))
        self.assertTrue(admissible_output("I would rather make tea. Rosa can wait."))
        self.assertTrue(admissible_output("I heard Rosa say, “Pretorius is late.”"))
    def test_only_narrative_input_and_safe_fallback(self):
        lines = []
        def render(text):
            lines.append(text)
            return "Pretorius is tired."
        guarded = govern_renderer(render)
        # #133: reject unowned evidence and unsafe control input, rather than
        # manufacturing a first-person report or silently altering it.
        for text in ("A historical account.\nI feel tired.", "I feel tired.\nstate_pressure=0.3"):
            with self.subTest(text=text):
                with self.assertRaises(PermissionError):
                    guarded(text)
                self.assertEqual(lines, [])
        with self.assertRaises(PermissionError):
            first_person_line("A historical account.")
        out = guarded("I feel tired.")
        self.assertEqual(lines, ["I feel tired."])
        self.assertTrue(admissible_output(out))
        self.assertNotEqual(out, "Pretorius is tired.")

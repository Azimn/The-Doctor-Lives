"""Synthetic development controls, not an imported AGID distribution."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from compile_agid import compile_rows, emit

FIXTURE = """write V: wrote | written | writing | writes
walk V: walked | walking | walks
freeze V: froze | frozen | freezing | freezes
read V: read | reading | reads
lie V: lay, lied 1 | lain | lying | lies
be V: was | were | been | being | am | are | is | are
conflict V: conflicted | conflicting | conflicts
conflict V: conflict | conflicting | conflicts
x V?: xed | xing | xs
"""
EXPECTED = [("freeze", "freezes", "froze"), ("read", "reads", "read"),
            ("walk", "walks", "walked"), ("write", "writes", "wrote")]


class CompileTests(unittest.TestCase):
    def test_rows_and_conflicts(self):
        self.assertEqual(compile_rows(FIXTURE), (EXPECTED, 3))
        self.assertEqual(compile_rows("\n".join(reversed(FIXTURE.splitlines()))),
                         (EXPECTED, 3))

    def test_empty_and_uncertain(self):
        for text in ("", "bogus V: x, y | z | a", "a V: x? | y | z"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                compile_rows(text)

    def test_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "fixture.txt"
            header = Path(tmp) / "verbs.inc"
            source.write_bytes(FIXTURE.encode("ascii"))
            command = [sys.executable, str(Path(__file__).with_name("compile_agid.py")),
                       str(source), str(header), "--sha256"]
            result = subprocess.run(command + ["0"*64], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(header.exists())
            subprocess.run(command + [hashlib.sha256(source.read_bytes()).hexdigest()],
                           check=True, capture_output=True)
            self.assertEqual(header.read_text(encoding="ascii"), emit(EXPECTED))


if __name__ == "__main__":
    if len(sys.argv) == 2 and not sys.argv[1].startswith("-"):
        rows, _ = compile_rows(FIXTURE)
        Path(sys.argv[1]).write_text(emit(rows), encoding="ascii")
    else:
        unittest.main()

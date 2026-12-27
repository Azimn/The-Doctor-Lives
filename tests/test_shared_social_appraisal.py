"""EC-R03 shared social-appraisal arithmetic and opt-in isolation."""
import ctypes
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / "research/minimus/runtime/social_appraisal.h"
PYTHON = ROOT / "doctor_lives/social_appraisal.py"
CASES = (
    # arousal, prior trust, prior irritation, expected
    (0.0, .5, 0.0, 0.0),
    (0.0, .9, 0.0, 0.0),
    (0.0, .1, .6, .22),
    (.2, .1, .6, .42),
    (.2, .9, .6, .26),
    (.95, 0.0, 1.0, 1.0),
    (-.2, .1, .6, .02),
)


class SharedSocialAppraisal(unittest.TestCase):
    @unittest.skipUnless(PYTHON.exists(), "ANIMUS implementation")
    def test_python_arousal_and_switch(self):
        from doctor_lives.social_appraisal import enabled, social_arousal
        for arousal, trust, irritation, expected in CASES:
            with self.subTest(trust=trust, irritation=irritation):
                self.assertAlmostEqual(social_arousal(arousal, trust, irritation), expected)
        for bad in ((float("nan"), .5, 0), (0, 1.1, 0), (0, .5, -1)):
            with self.assertRaises(ValueError):
                social_arousal(*bad)
        with patch.dict(os.environ, {"PRETORIUS_EXPERIMENTAL_SOCIAL_APPRAISAL": "0"}):
            self.assertFalse(enabled())
        with patch.dict(os.environ, {"PRETORIUS_EXPERIMENTAL_SOCIAL_APPRAISAL": "1"}):
            self.assertTrue(enabled())

    @unittest.skipUnless(NATIVE.exists() and shutil.which("cc"), "MINIMUS C99 compiler")
    def test_native_arousal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, lib = root / "probe.c", root / "probe.so"
            source.write_text('#include "social_appraisal.h"\n'
                              'int probe(double a,double t,double i,double *out)'
                              '{return social_arousal(a,t,i,out);}\n', encoding="utf-8")
            subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror",
                            "-pedantic", "-shared", "-fPIC", "-I", str(NATIVE.parent),
                            str(source), "-lm", "-o", str(lib)], check=True, capture_output=True)
            probe = ctypes.CDLL(str(lib)).probe
            probe.argtypes = [ctypes.c_double]*3 + [ctypes.POINTER(ctypes.c_double)]
            probe.restype = ctypes.c_int
            out = ctypes.c_double()
            for a, t, i, expected in CASES:
                self.assertEqual(probe(a, t, i, ctypes.byref(out)), 1)
                self.assertAlmostEqual(out.value, expected)
            for bad in ((float("nan"), .5, 0), (0, 1.1, 0), (0, .5, -1)):
                self.assertEqual(probe(*bad, ctypes.byref(out)), 0)


if __name__ == "__main__":
    unittest.main()

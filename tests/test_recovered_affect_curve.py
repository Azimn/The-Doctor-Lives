"""Cross-language checks against the recovered V4 integer formulas."""
import ctypes
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
PY=ROOT/"doctor_lives/recovered_affect_curve.py"
NATIVE=ROOT/"research/minimus/runtime/recovered_affect_curve.h"
# Expected results from the original C99 formulas, not fitted to behavior.
HYST=((0,200,200),(500,200,630),(500,-200,360),
      (-500,200,-360),(-500,-200,-630),(1000,1000,1000))
DECAY=((800,500,100,780),(-800,500,100,-780),(800,1000,100,800),
       (1,0,100,0),(0,0,100,0))
HAB=((255,3,0,32),(255,3,1,255),(9,1,0,5),(0,8,0,0))
ADAPT=((.8,.5,-.06,-.049),(.2,.5,.06,.049),
       (.8,.5,.06,.047),(.5,.5,.06,.06))


class RecoveredAffectCurve(unittest.TestCase):
    def check_curves(self,hyst,decay,hab,adapt):
        for x,d,out in HYST:
            self.assertEqual(hyst(x,d),out)
        for x,s,r,out in DECAY:
            self.assertEqual(decay(x,s,r),out)
        for x,n,g,out in HAB:
            self.assertEqual(hab(x,n,g),out)
        for x,t,d,out in ADAPT:
            self.assertAlmostEqual(adapt(x,t,d),out)

    @unittest.skipUnless(PY.exists(),"ANIMUS")
    def test_recovered_python(self):
        from doctor_lives.recovered_affect_curve import (
            affect_hysteresis_apply,affect_decay,affect_habituate,recovered_affect_delta)
        self.check_curves(affect_hysteresis_apply,affect_decay,affect_habituate,recovered_affect_delta)

    @unittest.skipUnless(NATIVE.exists() and shutil.which("cc"),"native C99")
    def test_recovered_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);src=p/"probe.c";lib=p/"probe.so"
            src.write_text('#include "recovered_affect_curve.h"\n'
                'int hyst(int a,int b){return legacy_affect_hysteresis_apply(a,b);}\n'
                'int decay(int a,int b,int c){return legacy_affect_decay(a,b,c);}\n'
                'int hab(int a,int b,int c){return legacy_affect_habituate(a,b,c);}\n'
                'double adapt(double a,double b,double c){return recovered_affect_delta(a,b,c);}\n'
                'int active(void){return recovered_affect_enabled();}\n')
            subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror","-pedantic",
                            "-shared","-fPIC","-I",str(NATIVE.parent),str(src),"-lm",
                            "-o",str(lib)],check=True,capture_output=True)
            dll=ctypes.CDLL(str(lib))
            dll.hyst.argtypes=[ctypes.c_int]*2
            dll.decay.argtypes=dll.hab.argtypes=[ctypes.c_int]*3
            dll.adapt.argtypes=[ctypes.c_double]*3
            dll.adapt.restype=ctypes.c_double
            self.check_curves(dll.hyst,dll.decay,dll.hab,dll.adapt)

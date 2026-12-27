"""Native typed comparison checks; not natural-language or behavior qualification."""
import ctypes as C
import itertools
import pathlib
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent

class Claim(C.Structure):
    _fields_ = [(n, C.c_uint32) for n in ('subject','predicate','object','speaker','attitude_owner')] + [(n,C.c_uint8) for n in ('polarity','modality','tense','act','object_class','resolved')]

def claim(obj=1, pol=1, mode=1, tense=1, act=1, speaker=1, owner=0, subject=1, pred=1, resolved=1):
    return Claim(subject,pred,obj,speaker,owner,pol,mode,tense,act,obj if obj <= 6 else 0,resolved)

def oracle(a,b):
    # Independent table-based specification of the restricted relation contract.
    if a.act == 2 or b.act == 2: return 1
    if (a.subject,a.predicate,a.tense) != (b.subject,b.predicate,b.tense): return 2
    different = a.object != b.object
    if different and frozenset((a.object,b.object)) not in ({1,2},{3,4},{5,6}): return 2
    cross = (a.speaker,a.attitude_owner) != (b.speaker,b.attitude_owner)
    if a.modality == 2 or b.modality == 2 or (different and not (a.polarity and b.polarity)):
        return 8 if cross else 5
    table = {(False,False):3,(False,True):4,(True,False):4,(True,True):3}
    return table[different,a.polarity != b.polarity] + (3 if cross else 0)

class NativeRelation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        lib = pathlib.Path(cls.tmp.name)/'relation.so'
        subprocess.run(['cc','-std=c99','-pedantic','-Wall','-Wextra','-Werror','-O2','-shared','-fPIC',str(HERE/'semantic_relation.c'),'-o',str(lib)],check=True)
        cls.lib = C.CDLL(str(lib))
        cls.lib.sr_compare.argtypes = [C.POINTER(Claim),C.POINTER(Claim)]
        cls.lib.sr_compare.restype = C.c_int

    def compare(self,a,b): return self.lib.sr_compare(C.byref(a),C.byref(b))

    def test_exhaustive_typed_contract(self):
        count=0
        for x,y,p,q,m,n,t,u,s,h in itertools.product(range(1,9),range(1,9),range(2),range(2),range(1,3),range(1,3),range(1,4),range(1,4),range(1,3),range(1,3)):
            a,b=claim(x,p,m,t,speaker=s),claim(y,q,n,u,speaker=h)
            self.assertEqual(self.compare(a,b),oracle(a,b))
            self.assertEqual(self.compare(a,b),self.compare(b,a))
            count+=1
        self.assertEqual(count,36864)

    def test_scope_and_questions(self):
        a=claim(act=3,owner=4)
        for b,expected in [(claim(act=3,owner=4),3),(claim(act=3,owner=5),6),(claim(act=2),1),(claim(subject=2),2),(claim(pred=2),2)]:
            self.assertEqual(self.compare(a,b),expected)

    def test_invalid(self):
        a=claim()
        for b in (claim(resolved=0),claim(pol=2),claim(mode=0),claim(tense=4),claim(act=0),claim(act=3),claim(subject=0),claim(speaker=0),claim(obj=0)):
            self.assertEqual(self.compare(a,b),0)
        b=claim(); b.object_class=2
        self.assertEqual(self.compare(a,b),0)
        b=claim(2); b.object_class=1
        self.assertEqual(self.compare(a,b),0)
        self.assertEqual(self.lib.sr_compare(None,C.byref(a)),0)

if __name__=='__main__': unittest.main(verbosity=2)

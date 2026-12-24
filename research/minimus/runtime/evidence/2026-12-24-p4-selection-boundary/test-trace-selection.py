import unittest, hashlib, importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location("trace",Path(__file__).with_name("trace-selection.py"))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Test(unittest.TestCase):
    def setUp(self):
        self.q="I see a folio"
        self.c=["a","b","c","d","root"];self.s=["a","b","c","root"]
        self.p={"decision_text_sha256":hashlib.sha256(self.q.encode()).hexdigest(),
                "mnemosyne_p4":{"selected_slot":3,"memory_id":"root"},
                "episode_context_scores":[["root",.05]]}
        self.a=(10,self.q,self.c[:],self.c[:])
    def call(self):return m.compare("policy_test",10,self.c,self.s,self.p,self.a,{"root"})
    def test_real_rerank(self):
        r=self.call()["roots"][0]
        self.assertEqual((r["candidate_rank"],r["selected_rank"],r["context_score"]),(5,4,.05))
    def test_wrong_query(self):
        self.a=(10,"other",self.c,self.c);self.assertRaisesRegex(ValueError,"query digest",self.call)
    def test_wrong_tick(self):
        self.a=(11,self.q,self.c,self.c);self.assertRaisesRegex(ValueError,"tick mismatch",self.call)
    def test_missing(self):
        self.a=None;self.assertRaisesRegex(ValueError,"missing matched",self.call)
    def test_reordered(self):
        self.a=(10,self.q,self.c,list(reversed(self.c)));self.assertRaisesRegex(ValueError,"ranked/candidate",self.call)
    def test_wrong_p4_slot(self):
        self.p["mnemosyne_p4"]["selected_slot"]=1;self.assertRaisesRegex(ValueError,"P4 selected",self.call)
    def test_outside(self):
        self.s=["a","b","c","outside"];self.assertRaisesRegex(ValueError,"invalid selection",self.call)
if __name__=="__main__":unittest.main()

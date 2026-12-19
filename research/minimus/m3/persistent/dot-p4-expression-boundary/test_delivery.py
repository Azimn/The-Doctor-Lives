import unittest
from delivery import guard

class Boundary(unittest.TestCase):
    def test_grounded_greeting(self):
        guard("Good day.","I can call to mind rain.",("mem_hidden",),{})
    def test_private_copy(self):
        with self.assertRaisesRegex(AssertionError,"private P4 text"):
            guard("I can call to mind  rain.","I can call to mind rain.",("mem_hidden",),{})
    def test_raw_lineage(self):
        with self.assertRaisesRegex(AssertionError,"private source identifier"):
            guard("Audit mem_hidden.","My own recollection.",("mem_hidden",),{})
    def test_raw_audit(self):
        with self.assertRaises(AssertionError):
            guard("Good day.","My own recollection.",("mem_hidden",),{"protected_fingerprint":"not public"})

if __name__=="__main__":
    unittest.main()

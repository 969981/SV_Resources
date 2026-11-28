import unittest
from scripts.resource_pipeline.SVNativeCatalogQueryAudit import pack, fallback_key

class CatalogQueryTest(unittest.TestCase):
    def test_keys(self):
        self.assertEqual(pack(25,3,1),0x100030019)
        self.assertEqual(pack(25,3,2,1),0x200030019)
        with self.assertRaises(ValueError):
            pack(65536,0,0)
    def test_order(self):
        probes=[]
        def lookup(k):
            probes.append(k)
            return k==pack(25,0,1)
        self.assertEqual(fallback_key(25,3,0,0,lookup),pack(25,0,1))
        self.assertEqual(probes,[pack(25,3,0),pack(25,3,1),pack(25,0,0),pack(25,0,1)])
    def test_special_and_missing(self):
        self.assertEqual(fallback_key(25,3,0,1,lambda k:k==0x200000000),0x200000000)
        self.assertEqual(fallback_key(999,0,2,0,lambda _:False),0x19)
if __name__=="__main__":
    unittest.main()

import unittest
from scripts.resource_pipeline.SVNativeDrawDataDisplayAudit import unpack_variant,pack_selection

class DrawDataDisplayTest(unittest.TestCase):
    def test_all_variants(self):
        self.assertEqual([unpack_variant(i) for i in range(8)],[(0,0),(0,1),(0,0),(0,1),(1,0),(1,1),(2,0),(2,1)])
        with self.assertRaises(ValueError): unpack_variant(8)
    def test_packed_layout(self):
        self.assertEqual(pack_selection(3,2,1,6),0x06010203)
        self.assertEqual(pack_selection(0x103,0x102,3,0x106),0x06010203)
        self.assertEqual(pack_selection(0,0,0,0),0)
if __name__=="__main__":unittest.main()

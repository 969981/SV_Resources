import unittest
from scripts.resource_pipeline.SVNativeRequestStateWriterAudit import store_offsets

class RequestStateWriterTest(unittest.TestCase):
    def test_unsigned_str(self):
        self.assertEqual(store_offsets(0xb9000000 | ((0xa0//4)<<10) | (19<<5)), (19,(0xa0,)))
        self.assertEqual(store_offsets(0xb9000000 | ((0xa4//4)<<10) | (19<<5)), (19,(0xa4,)))
        self.assertEqual(store_offsets(0xf9000000 | ((0xa0//8)<<10) | (19<<5)), (19,(0xa0,0xa4)))
    def test_pair_and_unscaled(self):
        self.assertEqual(store_offsets(0x29000000 | ((0xa0//4)<<15) | (19<<5)), (19,(0xa0,0xa4)))
        self.assertEqual(store_offsets(0xb8000000 | (0xa4<<12) | (19<<5)), (19,(0xa4,)))
    def test_reject_load_and_stack(self):
        self.assertIsNone(store_offsets(0xb9400000 | ((0xa0//4)<<10) | (19<<5)))
        self.assertIsNone(store_offsets(0xb9000000 | ((0xa0//4)<<10) | (31<<5)))
if __name__ == "__main__": unittest.main()

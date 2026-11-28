import tempfile
import unittest
from pathlib import Path
from scripts.resource_pipeline.SVNativeImageConsumerAudit import scan_c
from scripts.resource_pipeline.SVNativeImageSelectorFocus import branch

class ConsumerAuditTest(unittest.TestCase):
    def test_candidate_selection(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"01100000.c").write_text("x = *PTR_DAT_047d8948;\n")
            (p/"01100004.c").write_text("x = a + 0x140;\n")
            (p/"01100008.c").write_text("x = a << 0x20;\ny = b + 0x140;\n")
            (p/"0110000c.c").write_text("a = &LAB_02b2d900;\n")
            rows=scan_c(p)
            self.assertEqual([r["function"] for r in rows],["01100000","01100008","0110000c"])
            self.assertIn("catalog_global",rows[0]["groups"])
            self.assertIn("uikit_callback",rows[2]["groups"])
            self.assertTrue(all(r["status"]=="DECOMPILE_CANDIDATE" for r in rows))

    def test_branch(self):
        self.assertEqual(branch(0x94000058,0x1000),(0x1160,"BL"))
        self.assertEqual(branch(0x17ffffff,0x1000),(0xffc,"B"))
        self.assertIsNone(branch(0xd65f03c0,0x1000))

if __name__=="__main__":
    unittest.main()

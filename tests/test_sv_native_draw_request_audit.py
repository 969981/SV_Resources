import unittest
from scripts.resource_pipeline.SVNativeDrawRequestAudit import field_candidates, reachable

class DrawRequestAuditTest(unittest.TestCase):
    def test_same_variable_offsets(self):
        lines=["a = *(long *)(p + 0x40);","b = *(int *)(p + 0xa0);",
               "c = *(int *)(p + 0xa4);","d = *(long *)(q + 0x60);"]
        self.assertEqual(field_candidates(lines),{"p":{"40":[1],"a0":[2],"a4":[3]}})
        self.assertEqual(field_candidates(["p + 0x40","q + 0xa0","q + 0xa4"]),{})
    def test_bounded_cfg(self):
        region={
            0x100:{"mnemonic":"cbz","branch_target":0x110},
            0x104:{"mnemonic":"bl","branch_target":0x200},
            0x108:{"mnemonic":"b","branch_target":0x120},
            0x110:{"mnemonic":"ret"},
            0x114:{"mnemonic":"nop"},
        }
        seen,edges=reachable(region,0x100)
        self.assertEqual(seen,{0x100,0x104,0x108,0x110})
        self.assertTrue(any(e["target"]==0x200 and not e["followed"] for e in edges))
        self.assertTrue(any(e["target"]==0x120 and not e["followed"] for e in edges))
if __name__=="__main__": unittest.main()

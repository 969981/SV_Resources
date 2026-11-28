import struct
import tempfile
import unittest
from pathlib import Path
from scripts.resource_pipeline.SVNativeImageSelectorAudit import adr_target, add_target, collect_strings, xrefs, scan_c, segments

def adr(rd,imm,page=False):
    imm &= (1<<21)-1
    return (0x90000000 if page else 0x10000000)|((imm&3)<<29)|((imm>>2)<<5)|rd

class SelectorAuditTest(unittest.TestCase):
    def test_address_decoding(self):
        self.assertEqual(adr_target(adr(3,-16),0x1000),(0xff0,3,False))
        self.assertEqual(adr_target(adr(4,2,True),0x1234),(0x3000,4,True))
        self.assertEqual(add_target(0x91000000|(0x120<<10)|(4<<5)|5,0x3000,4),0x3120)
        self.assertIsNone(add_target(0x91000000|(3<<5),0x3000,4))
        self.assertIsNone(adr_target(0xd65f03c0,0x1000))

    def test_elf_xref(self):
        data=bytearray(0x200)
        data[:6]=b"\x7fELF\x02\x01"
        struct.pack_into("<H",data,18,183)
        struct.pack_into("<Q",data,32,64)
        struct.pack_into("<HH",data,54,56,2)
        struct.pack_into("<IIQQQQQQ",data,64,1,5,0x100,0x1000,0,8,8,0x1000)
        struct.pack_into("<IIQQQQQQ",data,120,1,4,0x180,0x3000,0,16,16,0x1000)
        struct.pack_into("<II",data,0x100,adr(4,2,True),0x91000000|(4<<5)|5)
        data[0x180:0x18a]=b"icon_item\0"
        seg=list(segments(data))
        strings=collect_strings(data,seg)
        self.assertEqual(strings[0]["va"],0x3000)
        self.assertEqual(xrefs(data,seg,strings)[0]["target"],0x3000)
        with self.assertRaises(ValueError):
            list(segments(b"not elf"))

    def test_ghidra_c_and_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"01000010.c").write_text("void FUN_01000010() { FUN_01000020(); }\n")
            (root/"01000020.c").write_text("void FUN_01000020() { f(DAT_01003000); }\n")
            files,hits,edges=scan_c(root,[{"va":0x3000,"tags":["item"]}],0x1000000)
            self.assertEqual(files,2)
            self.assertEqual(hits[0]["function"],"01000020")
            self.assertEqual(hits[0]["elf_string_vas"],[0x3000])
            self.assertEqual(edges[0]["caller"],"01000010")

if __name__=="__main__":
    unittest.main()

import hashlib
import json
import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from scripts.resource_pipeline.SVImageResourceAudit import audit
from scripts.resource_pipeline.SVImageResourceCore import png_header

def chunk(k,d):
    return struct.pack(">I",len(d))+k+d+struct.pack(">I",zlib.crc32(k+d))

class AuditTest(unittest.TestCase):
    def test_native_and_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            root=base/"input"
            rel="appli/tex/icon_ribbon/icon_ribbon_001/icon_ribbon_001.bntx"
            source=root/"virtual"/rel
            source.parent.mkdir(parents=True)
            data=bytearray(256)
            data[:4]=b"BNTX"
            struct.pack_into("<H",data,12,0xFEFF)
            struct.pack_into("<I",data,28,len(data))
            data[64:68]=b"BRTI"
            struct.pack_into("<II",data,64+0x24,1,1)
            source.write_bytes(data)
            row=dict(Status="OK",Hash="0123456789ABCDEF",Name=rel,Size=len(data),Sha256=hashlib.sha256(data).hexdigest(),PackName="a",PackOffset=0)
            ix=root/"_index"
            ix.mkdir()
            (ix/"export.jsonl").write_text(json.dumps(row)+"\n"+json.dumps(row)+"\n")
            png=root/"converted"/Path(rel).with_suffix(".png")
            png.parent.mkdir(parents=True)
            png.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"\0\0\0\0\xff"))+chunk(b"IEND",b""))
            r=audit(root,base/"out",True,1)
            self.assertTrue(r["native_manifest_complete"])
            self.assertEqual(r["duplicate_records"],1)
            self.assertEqual(r["image_status"],{"PNG_STRUCTURE_VERIFIED":1})
            self.assertEqual(r["confirmed_semantic_mappings"],0)
            source.write_bytes(b"wrong")
            r=audit(root,base/"out",True,1)
            self.assertEqual(r["image_status"],{"FAILED":1})
    def test_crc_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.png"
            p.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",b"1234567890123")[:-1])
            with self.assertRaises(ValueError):
                png_header(p)
    def test_conflict_and_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);root=base/"input";ix=root/"_index";ix.mkdir(parents=True)
            row=dict(Status="OK",Hash="0123456789ABCDEF",Name=None,Size=1,Sha256="A"*64)
            other={**row,"Name":"other.bin"}
            (ix/"export.jsonl").write_text(json.dumps(row)+"\n"+json.dumps(other)+"\n")
            r=audit(root,base/"out",False,1)
            self.assertFalse(r["native_manifest_complete"])
            self.assertEqual(r["unknown_paths"],1)
            self.assertEqual(len(r["conflicts"]),1)

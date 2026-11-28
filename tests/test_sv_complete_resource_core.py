import hashlib
import json
import sqlite3
import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from scripts.resource_pipeline.SVCompleteResourceCore import build

def chunk(k,d):
    return struct.pack(">I",len(d))+k+d+struct.pack(">I",zlib.crc32(k+d))

class CompleteResourceTest(unittest.TestCase):
    def fixture(self,base):
        root=base/"source"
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
        ix=root/"_index"
        ix.mkdir()
        row=dict(Status="OK",Hash="0123456789ABCDEF",Name=rel,Size=len(data),Sha256=hashlib.sha256(data).hexdigest(),PackName="pack.trpak",PackOffset=42)
        (ix/"export.jsonl").write_text(json.dumps(row)+"\n")
        png=root/"converted"/Path(rel).with_suffix(".png")
        png.parent.mkdir(parents=True)
        png.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"\0\0\0\0\xff"))+chunk(b"IEND",b""))
        return root,source,png,rel

    def test_export_and_reverse_lookup(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);root,source,png,rel=self.fixture(base)
            out=base/"SVCompleteResources"
            r=build(root,out,1)
            self.assertEqual(r["exported_images"],1)
            self.assertFalse(r["complete"])
            self.assertEqual(r["confirmed_business_mappings"],0)
            db=out/"SVResourceDatabase"
            with sqlite3.connect(db/"catalog.sqlite") as c:
                rec=c.execute("SELECT a.resource_id,a.output_path,n.source_path,n.pack_offset FROM asset a JOIN native_resource n USING(source_id) WHERE n.hash64=?",("0123456789ABCDEF",)).fetchone()
                self.assertEqual(rec[2:],(rel,42))
                self.assertEqual(c.execute("SELECT evidence_level FROM business_mapping WHERE resource_id=?",(rec[0],)).fetchone()[0],"CANDIDATE")
                self.assertEqual(c.execute("SELECT source_path FROM native_resource JOIN asset USING(source_id) WHERE output_path=?",(rec[1],)).fetchone()[0],rel)
            self.assertEqual((out/rec[1]).read_bytes(),png.read_bytes())
            with sqlite3.connect(db/"images.sqlite") as c:
                self.assertEqual(c.execute("SELECT resource_id FROM images").fetchone()[0],rec[0])
            for name in ("models","maps","pokemon","localization"):
                self.assertTrue((db/(name+".sqlite")).is_file())
                self.assertEqual(r["domains"][name],"PLANNED")
            with self.assertRaises(FileExistsError):
                build(root,out,1)

    def test_metadata_and_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);root,source,png,rel=self.fixture(base)
            r=build(root,base/"metadata",1,metadata_only=True)
            self.assertEqual(r["exported_images"],0)
            source.write_bytes(b"corrupt")
            out=base/"failed"
            with self.assertRaises(ValueError):
                build(root,out,1)
            self.assertFalse(out.exists())

if __name__=="__main__":
    unittest.main()

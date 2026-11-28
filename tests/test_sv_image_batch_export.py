import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.resource_pipeline import SVImageBatchExport as batch

class BatchTest(unittest.TestCase):
    def test_selection(self):
        self.assertTrue(batch.selected("pokemon/data/pm0001/pm0001_00_00/icon/a.bntx","pokemon"))
        self.assertFalse(batch.selected("pokemon/data/pm0001/model/a.bntx","pokemon"))
        self.assertTrue(batch.selected("appli/tex/icon_item/item_0001/a.bntx","items"))
        self.assertTrue(batch.selected("appli/tex/icon_ribbon/icon_ribbon_001/a.bntx","ribbons"))
        self.assertTrue(batch.selected("appli/data/status/a.arc","ui"))
        self.assertFalse(batch.selected("appli/data/status/a.bntx","ui"))

    def test_missing_source_and_count_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"root"
            root.mkdir()
            r=dict(path="appli/data/test.arc",hash64="A"*16,sha256="B"*64,size=4,status="OK")
            with patch.object(batch,"inventory",return_value=({"A"*16:r},[],0)):
                out=Path(tmp)/"out"
                result=batch.run(root,out,"ui",expected=1,expected_native=1)
                self.assertFalse(result["complete"])
                self.assertEqual(result["counts"]["source_FAILED"],1)
                self.assertEqual(len((out/"evidence/sources.jsonl").read_text().splitlines()),1)
                with self.assertRaises(FileExistsError):
                    batch.run(root,out,"ui",expected=1,expected_native=1)
                with self.assertRaises(ValueError):
                    batch.run(root,root/"out","ui",expected=1,expected_native=1)

    def test_valid_ui_member_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"root"
            p="appli/data/test.arc"
            src=root/"virtual"/p
            src.parent.mkdir(parents=True)
            src.write_bytes(b"SARC")
            row=dict(path=p,hash64="A"*16,sha256=batch.digest(b"SARC"),size=4,status="OK")
            member=dict(member_index=3,parent_chain=[1],name="timg/test.bntx",offset=0,size=4,sha256=batch.digest(b"SARC"),magic="424e5458",textures=[dict(ordinal=0,name="sample",width=32,height=32)])
            with patch.object(batch,"inventory",return_value=({"A"*16:row},[],0)), patch.object(batch,"members",return_value=[member]):
                out=Path(tmp)/"out"
                result=batch.run(root,out,"ui",expected=1,expected_native=1)
                self.assertTrue(result["complete"])
                self.assertFalse(result["pixel_equivalence_proven"])
                tex=json.loads((out/"evidence/textures.jsonl").read_text())
                self.assertEqual(tex["member_chain"],[1,3])
                self.assertEqual(tex["status"],"STRUCTURE_PARSED")
                self.assertEqual(tex["source_sha256"],row["sha256"])
                self.assertNotIn("output_path",tex)

class BatchCatalogTest(unittest.TestCase):
    def test_import_and_reverse_lookup(self):
        import sqlite3
        import struct
        import zlib
        from scripts.resource_pipeline.SVCompleteResourceCore import build
        from scripts.resource_pipeline.SVImageBatchCatalog import import_batches
        from scripts.resource_pipeline import SVCompleteResourceCore as core
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            root=base/"source"
            ix=root/"_index"
            ix.mkdir(parents=True)
            p="appli/tex/icon_item/item_0001/item_0001.bntx"
            h="A"*16
            sha="B"*64
            (ix/"export.jsonl").write_text(json.dumps(dict(Status="OK",Hash=h,Name=p,Size=256,Sha256=sha))+"\n")
            batchroot=base/"batch"
            ev=batchroot/"evidence"
            ev.mkdir(parents=True)
            source=dict(source_path=p,hash64=h,source_sha256=sha,group="items")
            member=dict(**source,member_chain=[0],member_name="",member_offset=0,member_size=256,member_sha256=sha,magic="424e5458",texture_count=1)
            output=f"png/{h}/0/00000.png"
            png=batchroot/output
            png.parent.mkdir(parents=True)
            def chunk(k,data):
                return struct.pack(">I",len(data))+k+data+struct.pack(">I",zlib.crc32(k+data))
            png.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"\0\0\0\0\xff"))+chunk(b"IEND",b""))
            tex=dict(**{k:v for k,v in member.items() if k!="texture_count"},ordinal=0,name="item_0001",width=1,height=1,format_code="0x00000001",status="PNG_STRUCTURE_VERIFIED",output_path=output,sha256=batch.digest(png.read_bytes()))
            for name,row in (("sources",{**source,"status":"DECODED"}),("members",member),("textures",tex)):
                (ev/(name+".jsonl")).write_text(json.dumps(row)+"\n")
            (ev/"summary.json").write_text(json.dumps(dict(group="items",complete=True,expected_sources=1,actual_sources=1,native_count=1,counts={"members":1,"PNG_STRUCTURE_VERIFIED":1})))
            with patch.dict(batch.EXPECTED,{"items":1}):
                out=base/"SVCompleteResources"
                result=build(root,out,1,batch_roots=[batchroot])
                self.assertEqual(result["exported_images"],1)
                self.assertEqual(result["batch_import"]["native_textures"],1)
                from contextlib import closing
                with closing(sqlite3.connect(out/"SVResourceDatabase/catalog.sqlite")) as db:
                    row=db.execute("""SELECT n.source_path,a.output_path,t.name,m.member_chain FROM native_image_texture t
                        JOIN native_image_member m USING(member_id) JOIN native_resource n USING(source_id)
                        JOIN asset a ON a.resource_id=t.resource_id""").fetchone()
                    self.assertEqual(row[0],p)
                    self.assertEqual(row[2:],("item_0001","[0]"))
                    self.assertEqual((out/row[1]).read_bytes(),png.read_bytes())
                png.write_bytes(b"broken")
                invalid=base/"invalid"
                with self.assertRaises(ValueError):
                    build(root,invalid,1,batch_roots=[batchroot])
                self.assertFalse(invalid.exists())

if __name__=="__main__":
    unittest.main()

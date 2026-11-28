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

if __name__=="__main__":
    unittest.main()

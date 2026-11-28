import struct
import unittest
from scripts.resource_pipeline.SVPokemonIconMapping import resolve as pokemon
from scripts.resource_pipeline.SVItemIconMapping import resolve as item
from scripts.resource_pipeline.SVUIArchiveCore import bntx,sarc

def source(path):
    return {path:dict(hash64="1234567890ABCDEF",sha256="A"*64,status="OK")}

class MappingTest(unittest.TestCase):
    def test_species_and_shared_icon(self):
        p="pokemon/data/pm1012/pm1012_00_00/icon/pm1012_00_00_00.bntx"
        e=dict(species_info={"species":908},icon_path="pm1012/pm1012_00_00/pm1012_00_00_00.bntx")
        r=pokemon([e,{**e,"species_info":{"species":908,"form":1}}],source(p))
        self.assertEqual([x["form_id"] for x in r],[0,1])
        self.assertTrue(all(x["source_path"]==p and x["evidence"]=="NATIVE_CATALOG_REFERENCE" for x in r))
    def test_item_icon_not_numeric_assumption(self):
        p="appli/tex/icon_item/item_0001/item_0001.bntx"
        r=item([{"Id":100,"IconName":"item_0001","ItemType":"ITEMTYPE_BALL"},{"Id":101,"IconName":"missing"}],source(p))
        self.assertEqual(r[0]["source_path"],p)
        self.assertEqual(r[0]["item_id"],100)
        self.assertEqual(r[1]["evidence"],"UNRESOLVED")
    def test_multitexture_pointer_table(self):
        data=bytearray(512)
        data[:4]=b"BNTX";data[0x20:0x24]=b"NX  "
        struct.pack_into("<H",data,0xc,0xfeff)
        struct.pack_into("<I",data,0x1c,len(data))
        struct.pack_into("<IQ",data,0x24,2,0x50)
        struct.pack_into("<QQ",data,0x50,0x70,0xf0)
        for i,off in enumerate((0x70,0xf0)):
            data[off:off+4]=b"BRTI"
            struct.pack_into("<H",data,off+0x16,1)
            struct.pack_into("<IIII",data,off+0x24,32+i,64,1,1)
            name=0x180+i*16
            struct.pack_into("<Q",data,off+0x60,name)
            struct.pack_into("<H",data,name,2);data[name+2:name+4]=b"aa" if i==0 else b"bb"
        self.assertEqual([(x["name"],x["width"]) for x in bntx(data)],[("aa",32),("bb",33)])
        struct.pack_into("<Q",data,0x58,0x70)
        with self.assertRaises(ValueError):
            bntx(data)
    def test_sarc_member_bounds(self):
        data=bytearray(0x84)
        data[:4]=b"SARC"
        struct.pack_into("<HHII",data,4,0x14,0xfeff,len(data),0x80)
        data[0x14:0x18]=b"SFAT"
        struct.pack_into("<HHI",data,0x18,12,1,0x65)
        struct.pack_into("<IIII",data,0x20,1,0x1000000,0,4)
        data[0x30:0x34]=b"SFNT"
        struct.pack_into("<H",data,0x34,8)
        data[0x38:0x3a]=b"a\0"
        data[0x80:]=b"TEST"
        r=list(sarc(data))
        self.assertEqual((r[0]["name"],r[0]["offset"],r[0]["size"]),("a",0x80,4))
        struct.pack_into("<I",data,0x2c,999)
        with self.assertRaises(ValueError):
            list(sarc(data))

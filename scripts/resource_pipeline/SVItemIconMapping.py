"""Resolve item icons from explicit native Id/IconName fields, not filenames alone."""
import argparse
import csv
import json
import re
import subprocess
import tempfile
from pathlib import Path
from collections import Counter
from . import cli, schema_flatbuffers
from .SVArchiveCore import inventory,local_path

SOURCE="world/data/item/itemdata/itemdata_array.bin"
SCHEMA_ROOT=Path(__file__).resolve().parents[2]/"tools/pkNX/FlatBuffers/SV"
SCHEMA="Item/Schemas/ItemDataArray.fbs"

def resolve(entries,paths):
    rows=[]
    seen=set()
    for e in entries:
        id=e.get("Id",0)
        name=e.get("IconName","")
        if type(id)!=int or id<0 or id in seen or not isinstance(name,str):
            raise ValueError("invalid or duplicate ItemData ID")
        seen.add(id)
        token=name.removesuffix(".bntx")
        p="appli/tex/icon_item/"+token+"/"+token+".bntx" if re.fullmatch(r"[A-Za-z0-9_]+",token) else ""
        source=paths.get(p)
        evidence="NATIVE_ITEM_ICON_REFERENCE" if source and source["status"]=="OK" else "UNRESOLVED"
        # Native IconName uses e.g. item_001, whereas the archive uses item_0001.
        # Padding is a candidate normalization, not a proven runtime selector.
        if evidence=="UNRESOLVED" and re.fullmatch(r"item_\d+",token):
            normalized="item_"+str(int(token[5:])).zfill(4)
            candidate="appli/tex/icon_item/"+normalized+"/"+normalized+".bntx"
            if candidate in paths and paths[candidate]["status"]=="OK":
                p,source,evidence=candidate,paths[candidate],"CANDIDATE_ZERO_PAD"
        rows.append(dict(item_id=id,icon_name=name,item_type=e.get("ItemType","ITEMTYPE_POCKET"),field_pocket=e.get("FieldPocket","FPOCKET_DRUG"),source_path=p,hash64=source["hash64"] if source else "",sha256=source["sha256"] if source else "",evidence=evidence))
    return rows

def run(root,out,flatc="flatc"):
    rows,conflicts,_=inventory(root)
    if conflicts:
        raise ValueError("manifest conflicts")
    paths={r["path"]:r for r in rows.values()}
    rec=paths[SOURCE]
    src=local_path(root,"virtual",SOURCE)
    if rec["status"]!="OK" or cli.digest(src)!=rec["sha256"] or src.stat().st_size!=rec["size"]:
        raise ValueError("item table native mismatch")
    schema=SCHEMA_ROOT/SCHEMA
    good,why=schema_flatbuffers.verify_flatbuffer_table(src)
    if not good:
        raise ValueError(why)
    includes=[]
    schema_dirs={p.parent for p in SCHEMA_ROOT.rglob("*.fbs")}
    schema_dirs.update(p.parent for p in schema_dirs.copy() if p.name in ("Shared","Entity","PokeData"))
    schema_dirs.add(SCHEMA_ROOT/"Shared/Schemas")
    for folder in sorted(schema_dirs):
        includes.extend(["-I",str(folder)])
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([flatc,"--json","--strict-json","--raw-binary",*includes,"-o",d,str(schema),"--",str(src)],check=True,timeout=60)
        entries=json.loads((Path(d)/(src.stem+".json")).read_text("utf-8"))["Table"]
    if not entries:
        raise ValueError("empty ItemData")
    result=resolve(entries,paths)
    out.mkdir(parents=True,exist_ok=True)
    with (out/"ItemIconMapping.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(result[0]))
        w.writeheader();w.writerows(result)
    summary=dict(source=SOURCE,source_sha256=rec["sha256"],schema=SCHEMA,schema_sha256=cli.digest(schema),entries=len(result),counts=dict(Counter(x["evidence"] for x in result)),ball_rows=sum(x["item_type"] in ("ITEMTYPE_BALL",5) for x in result))
    (out/"item-icon-summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--flatc",default="flatc")
    a=p.parse_args()
    print(json.dumps(run(a.root,a.out,a.flatc),indent=2))
if __name__=="__main__":
    main()

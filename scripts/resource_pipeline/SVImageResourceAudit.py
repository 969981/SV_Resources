"""Generate a read-only native inventory, path dictionary and image audit."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path, PurePosixPath
from .SVArchiveCore import inventory
from .SVImageResourceCore import inspect

def write_jsonl(path,rows):
    with path.open("w",encoding="utf-8",newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n")

def audit(root,out,verify_local=False,expected=None,prefixes=()):
    root,out=root.resolve(),out.resolve()
    if out==root or out.is_relative_to(root):
        raise ValueError("output must be outside source tree")
    rows,conflicts,duplicates=inventory(root)
    if not rows:
        raise ValueError("no extraction records")
    out.mkdir(parents=True,exist_ok=True)
    records=sorted(rows.values(),key=lambda r:r["hash64"])
    write_jsonl(out/"native_inventory.jsonl",records)
    with (out/"hash_dictionary.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f)
        w.writerow(["hash64","virtual_path","name_status","source_sha256","pack","pack_offset"])
        for r in records:
            w.writerow([r["hash64"],r["path"],"UNKNOWN" if r["path"].startswith("_unknown/") else "RECORDED",r["sha256"],r["pack"],r["pack_offset"]])
    images=[]
    for r in records:
        p=PurePosixPath(r["path"])
        ext=p.suffix.lower()
        if ext!=".bntx" and not (p.parts[:2]==("appli","data") and ext in (".arc",".sarc")):
            continue
        local=verify_local and (not prefixes or any(r["path"]==x or r["path"].startswith(x+"/") for x in prefixes))
        images.append(inspect(root,r,local))
    write_jsonl(out/"image_inventory.jsonl",images)
    with (out/"icon_mapping_candidates.csv").open("w",encoding="utf-8",newline="") as f:
        fields=["path","hash64","category","resource_token","mapping_evidence","status_image","output_path"]
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore")
        w.writeheader()
        w.writerows(r for r in images if r["resource_token"])
    result={"game_version":"4.0.0","source_edition":"Violet","native_hashes":len(rows),"expected_native_hashes":expected,"duplicate_records":duplicates,"conflicts":conflicts,"native_status":dict(Counter(r["status"] for r in records)),"unknown_paths":sum(r["path"].startswith("_unknown/") for r in records),"extensions":dict(Counter(PurePosixPath(r["path"]).suffix.lower() for r in records)),"image_categories":dict(Counter(r["category"] for r in images)),"image_status":dict(Counter(r["status_image"] for r in images)),"scope":list(prefixes),"verified_local":verify_local,"confirmed_semantic_mappings":0,"pixel_equivalence_proven":False,"nested_ui_members_complete":False,"multi_texture_complete":False}
    result["native_manifest_complete"]=expected is not None and len(rows)==expected and not conflicts and result["native_status"].get("OK")==expected
    (out/"summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--expected-native",type=int)
    p.add_argument("--verify-local",action="store_true")
    p.add_argument("--prefix",action="append",default=[])
    a=p.parse_args()
    r=audit(a.root,a.out,a.verify_local,a.expected_native,a.prefix)
    print(json.dumps(r,ensure_ascii=False,indent=2))
    return 2 if r["conflicts"] or (a.expected_native is not None and not r["native_manifest_complete"]) or r["image_status"].get("FAILED") else 0

if __name__=="__main__":
    raise SystemExit(main())

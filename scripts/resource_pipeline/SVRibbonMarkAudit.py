"""Native manifest audit for ribbon/mark UI and data evidence; no ID inference."""
import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path, PurePosixPath
from .SVArchiveCore import inventory

def audit(root,out):
    rows,conflicts,_=inventory(root)
    if conflicts:
        raise ValueError("manifest conflicts")
    results=[]
    for row in rows.values():
        p=row["path"]
        parts=PurePosixPath(p).parts
        if parts[:3]==("appli","tex","icon_ribbon") and p.endswith(".bntx"):
            kind="RIBBON_MARK_TEXTURE"
            token=PurePosixPath(p).stem
        elif re.search(r"ribbon|akashi|marking|medal",p,re.I):
            kind="NATIVE_REFERENCE_CANDIDATE"
            token=""
        else:
            continue
        results.append(dict(kind=kind,source_path=p,hash64=row["hash64"],sha256=row["sha256"],resource_token=token,evidence="CANDIDATE",status=row["status"]))
    results.sort(key=lambda r:r["source_path"])
    out.mkdir(parents=True,exist_ok=True)
    with (out/"RibbonMarkCandidates.csv").open("w",encoding="utf-8",newline="") as f:
        fields=["kind","source_path","hash64","sha256","resource_token","evidence","status"]
        w=csv.DictWriter(f,fieldnames=fields)
        w.writeheader();w.writerows(results)
    summary=dict(counts=dict(Counter(r["kind"] for r in results)),confirmed_ribbon_mark_ids=0)
    (out/"ribbon-mark-summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(audit(a.root,a.out),indent=2))
if __name__=="__main__":
    main()

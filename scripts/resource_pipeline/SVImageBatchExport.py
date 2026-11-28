"""SV-I01–05: decode real standalone BNTX and audit nested UI members.
Outputs are local; evidence JSONL excludes raw game assets.
"""
import argparse
import json
import subprocess
import tempfile
import shutil
from collections import Counter
from pathlib import Path, PurePosixPath
from .SVArchiveCore import inventory, local_path
from .SVUIArchiveCore import bntx, sarc, digest
from .SVImageResourceCore import classify, png_header
from . import cli

SAMPLES = {
    "appli/data/bag/bag_pp_00.arc": 10,
    "appli/data/status/status_poke_ribbon_00.arc": 11,
}
EXPECTED = {"sample": 2, "pokemon": 2038, "items": 2558, "ribbons": 113, "ui": 953}

def selected(path, group):
    p = PurePosixPath(path)
    if group == "sample":
        return path in SAMPLES
    if group == "ui":
        return p.parts[:2] == ("appli", "data") and p.suffix.lower() in (".arc", ".sarc")
    return p.suffix.lower() == ".bntx" and classify(path) == {
        "pokemon": "pokemon_icons", "items": "icon_item", "ribbons": "icon_ribbon"
    }[group]

def members(data):
    if data[:4] == b"BNTX":
        return [dict(member_index=0, parent_chain=[], name="", offset=0,
                     size=len(data), sha256=digest(data), magic="424e5458",
                     textures=bntx(data))]
    if data[:4] == b"SARC":
        return list(sarc(data))
    raise ValueError("unsupported container magic: " + data[:4].hex())

def decode(exe, data, member, dest, scratch):
    expected = member["textures"]
    payload = data[member["offset"]:member["offset"]+member["size"]]
    if digest(payload) != member["sha256"]:
        raise ValueError("member SHA256 mismatch")
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        src = Path(tmp)/"source.bntx"
        src.write_bytes(payload)
        proc = subprocess.run([str(exe), str(src), str(dest)], capture_output=True,
                              text=True, timeout=180)
    report = json.loads((dest/"textures.json").read_text(encoding="utf-8"))
    if report["source_sha256"].upper() != member["sha256"] or report["texture_count"] != len(expected):
        raise ValueError("decoder source or count mismatch")
    if len(report["results"]) != len(expected):
        raise ValueError("decoder result count mismatch")
    results = []
    for actual, tex in zip(report["results"], expected, strict=True):
        if tuple(actual[k] for k in ("ordinal","name","width","height")) != tuple(tex[k] for k in ("ordinal","name","width","height")):
            raise ValueError("decoder texture identity mismatch")
        result = {**tex, **actual}
        if actual["status"] == "DECODED":
            name = f'{tex["ordinal"]:05d}.png'
            if actual["file"] != name:
                raise ValueError("unexpected decoder filename")
            png = dest/name
            if png_header(png) != (tex["width"],tex["height"]) or cli.digest(png).upper() != actual["sha256"].upper():
                raise ValueError("PNG verification failed")
            result["status"] = "PNG_STRUCTURE_VERIFIED"
        results.append(result)
    failures = sum(r["status"] != "PNG_STRUCTURE_VERIFIED" for r in results)
    if report["failed"] != failures or bool(proc.returncode) != bool(failures):
        raise ValueError("decoder exit/report mismatch")
    return results

def run(root, out, group, exe=None, expected=None, expected_native=408641):
    root, out = root.resolve(), out.resolve()
    if out == root or out.is_relative_to(root) or root.is_relative_to(out):
        raise ValueError("output and native tree must be disjoint")
    if out.exists():
        raise FileExistsError("choose a new output directory")
    if group != "ui":
        if exe is None or not exe.is_file():
            raise ValueError("built SV.BntxExport executable required")
        exe = exe.resolve()
    rows, conflicts, _ = inventory(root)
    if conflicts or len(rows) != expected_native or any(r["status"] != "OK" for r in rows.values()):
        raise ValueError("native manifest count/status/conflicts failed")
    candidates = sorted((r for r in rows.values() if selected(r["path"],group)), key=lambda r:r["path"])
    expected = EXPECTED[group] if expected is None else expected
    out.mkdir(parents=True)
    evidence = out/"evidence"
    evidence.mkdir()
    counts = Counter()
    with tempfile.TemporaryDirectory(dir=out) as scratch, (evidence/"sources.jsonl").open("w",encoding="utf-8") as sources, (evidence/"members.jsonl").open("w",encoding="utf-8") as member_log, (evidence/"textures.jsonl").open("w",encoding="utf-8") as textures:
        def emit(f, row):
            f.write(json.dumps(row,ensure_ascii=False)+"\n")
        for row in candidates:
            p = row["path"]
            base = dict(source_path=p, source_sha256=row["sha256"], hash64=row["hash64"], group=group)
            try:
                src = local_path(root,"virtual",p)
                data = src.read_bytes()
                if len(data)!=row["size"] or digest(data)!=row["sha256"]:
                    raise ValueError("native source size/SHA256 mismatch")
                parsed = members(data)
                if not parsed:
                    raise ValueError("empty container")
                counts["parsed_sources"] += 1
                failed = False
                selected_textures = 0
                for m in parsed:
                    counts["members"] += 1
                    chain = [*m.get("parent_chain",[]),m["member_index"]]
                    info = {**base, "member_chain":chain, "member_name":m["name"],
                            "member_offset":m["offset"], "member_size":m["size"],
                            "member_sha256":m["sha256"], "magic":m["magic"]}
                    emit(member_log,{**info,"texture_count":len(m["textures"])})
                    counts["discovered_textures"] += len(m["textures"])
                    if not m["textures"]:
                        continue
                    if group == "ui":
                        for tex in m["textures"]:
                            emit(textures,{**info,**tex,"status":"STRUCTURE_PARSED"})
                        continue
                    if group == "sample" and m["name"] != "timg/__Combined.bntx":
                        continue
                    selected_textures += len(m["textures"])
                    dest = out/"png"/row["hash64"]/("-".join(map(str,chain)))
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    try:
                        decoded = decode(exe,data,m,dest,scratch)
                        for tex in decoded:
                            counts[tex["status"]] += 1
                            if tex["status"] == "PNG_STRUCTURE_VERIFIED":
                                tex["output_path"] = (dest/tex["file"]).relative_to(out).as_posix()
                            else:
                                failed = True
                            emit(textures,{**info,**tex})
                    except Exception as e:
                        failed = True
                        counts["failed_members"] += 1
                        if dest.exists():
                            shutil.rmtree(dest)
                        for tex in m["textures"]:
                            counts["FAILED"] += 1
                            emit(textures,{**info,**tex,"status":"FAILED","error":str(e)})
                if group == "sample" and selected_textures != SAMPLES[p]:
                    failed = True
                if group != "ui" and selected_textures == 0:
                    failed = True
                status = "FAILED" if failed else ("STRUCTURE_PARSED" if group=="ui" else "DECODED")
            except Exception as e:
                status = "FAILED"
                base["error"] = str(e)
            counts["source_"+status] += 1
            emit(sources,{**base,"status":status})
    good = counts["source_STRUCTURE_PARSED" if group=="ui" else "source_DECODED"]
    complete = len(candidates)==expected and good==expected and not counts["source_FAILED"]
    if group=="sample":
        complete = complete and counts["PNG_STRUCTURE_VERIFIED"]==21
    summary = dict(group=group,expected_sources=expected,actual_sources=len(candidates),
                   native_count=len(rows),counts=dict(counts),complete=complete,
                   pixel_equivalence_proven=False,semantic_mapping_complete=False)
    (evidence/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--group",choices=EXPECTED,required=True)
    p.add_argument("--decoder",type=Path)
    a=p.parse_args()
    result=run(a.root,a.out,a.group,a.decoder)
    print(json.dumps(result,indent=2))
    return 0 if result["complete"] else 2

if __name__=="__main__":
    raise SystemExit(main())

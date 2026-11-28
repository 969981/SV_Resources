"""Import verified SV batch evidence into the standard image catalog (SV-I09).

Only existing validated PNGs become assets. A structure-only texture remains a
native texture record, never an exported image. All paths are local and relative.
"""
import json
import shutil
from collections import Counter
from pathlib import Path, PurePosixPath
from .SVImageResourceCore import png_header
from . import cli

SQL = """
CREATE TABLE native_image_member(
 member_id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES native_resource(source_id),
 member_chain TEXT NOT NULL, member_name TEXT NOT NULL, member_offset INTEGER NOT NULL,
 member_size INTEGER NOT NULL, member_sha256 TEXT NOT NULL, magic TEXT NOT NULL,
 texture_count INTEGER NOT NULL, UNIQUE(source_id,member_chain));
CREATE TABLE native_image_texture(
 texture_id TEXT PRIMARY KEY, member_id TEXT NOT NULL REFERENCES native_image_member(member_id),
 ordinal INTEGER NOT NULL, name TEXT NOT NULL, width INTEGER NOT NULL, height INTEGER NOT NULL,
 format_code TEXT NOT NULL, status TEXT NOT NULL, resource_id TEXT REFERENCES asset(resource_id),
 UNIQUE(member_id,ordinal));
CREATE INDEX native_texture_asset ON native_image_texture(resource_id);
CREATE TABLE batch_import(
 group_name TEXT PRIMARY KEY, expected_sources INTEGER NOT NULL, actual_sources INTEGER NOT NULL,
 summary_json TEXT NOT NULL);
"""

def jsonl(path):
    with path.open(encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)

def checked_png(root, row):
    rel = PurePosixPath(row["output_path"])
    if rel.is_absolute() or ".." in rel.parts or not rel.parts or rel.parts[0] != "png":
        raise ValueError("unsafe batch PNG path")
    expected = PurePosixPath("png", row["hash64"], "-".join(map(str,row["member_chain"])), f'{row["ordinal"]:05d}.png')
    if rel != expected:
        raise ValueError("batch PNG identity/path mismatch")
    p = root.joinpath(*rel.parts)
    if not p.resolve().is_relative_to(root.resolve()) or p.is_symlink() or not p.is_file():
        raise ValueError("batch PNG not local")
    if png_header(p) != (row["width"],row["height"]) or cli.digest(p).upper()!=row["sha256"].upper():
        raise ValueError("batch PNG hash or dimensions differ")
    return p

def import_batches(tmp, dbs, roots, identity):
    cat, images = dbs["catalog"], dbs["images"]
    cat.executescript(SQL)
    groups = {}
    for root in roots:
        root = Path(root).resolve()
        summary = json.loads((root/"evidence/summary.json").read_text(encoding="utf-8"))
        g = summary["group"]
        if g not in ("sample","pokemon","items","ribbons","ui") or g in groups:
            raise ValueError("unexpected or duplicate batch group")
        if not summary["complete"] or summary["actual_sources"]!=summary["expected_sources"]:
            raise ValueError("incomplete batch: "+g)
        from .SVImageBatchExport import EXPECTED
        if summary["expected_sources"] != EXPECTED[g]:
            raise ValueError("batch scope differs from expected: "+g)
        if summary["native_count"] != cat.execute("SELECT COUNT(*) FROM native_resource").fetchone()[0]:
            raise ValueError("batch native inventory count differs")
        groups[g] = (root,summary)
    categories = {"pokemon":"pokemon/icons","items":"items","ribbons":"ribbons",
                  "sample":"ui","ui":"ui"}
    exported = 0
    for group,(root,summary) in sorted(groups.items(),key=lambda x:x[0]=="ui"):
        cat.execute("INSERT INTO batch_import VALUES(?,?,?,?)",(group,summary["expected_sources"],summary["actual_sources"],json.dumps(summary,sort_keys=True)))
        e = root/"evidence"
        sources = {}
        from .SVImageBatchExport import selected
        for row in jsonl(e/"sources.jsonl"):
            if row["group"]!=group or not selected(row["source_path"],group) or row["status"] != ("STRUCTURE_PARSED" if group=="ui" else "DECODED"):
                raise ValueError("batch source scope/status mismatch")
            found = cat.execute("SELECT source_id,size_bytes FROM native_resource WHERE hash64=? AND source_path=? AND sha256=? AND extraction_status='OK'",(row["hash64"],row["source_path"],row["source_sha256"])).fetchone()
            if not found or row["hash64"] in sources:
                raise ValueError("batch source not unique in native manifest")
            sources[row["hash64"]] = (found[0],found[1],row["source_path"],row["source_sha256"])
        if len(sources)!=summary["actual_sources"]:
            raise ValueError("batch source record count mismatch")
        members = {}
        def source(row):
            s=sources[row["hash64"]]
            if row["source_path"]!=s[2] or row["source_sha256"]!=s[3] or row["group"]!=group:
                raise ValueError("batch record source mismatch")
            return s
        def key(row):
            chain=row["member_chain"]
            if not chain or any(type(i)!=int or i<0 for i in chain):
                raise ValueError("invalid member chain")
            return (row["hash64"],json.dumps(chain,separators=(",",":")))
        for row in jsonl(e/"members.jsonl"):
            sid,size,_,_=source(row)
            k=key(row)
            off,n=row["member_offset"],row["member_size"]
            if k in members or off<0 or n<0 or off+n>size:
                raise ValueError("duplicate or out-of-bounds batch member")
            mid=identity("member",sid,k[1])
            vals=(mid,sid,k[1],row["member_name"],off,n,row["member_sha256"],row["magic"],row["texture_count"])
            existing=cat.execute("SELECT * FROM native_image_member WHERE member_id=?",(mid,)).fetchone()
            if existing is not None and existing!=vals:
                raise ValueError("conflicting member evidence")
            if existing is None:
                cat.execute("INSERT INTO native_image_member VALUES(?,?,?,?,?,?,?,?,?)",vals)
            members[k]=(mid,row)
        if len(members)!=summary["counts"]["members"]:
            raise ValueError("batch member record count mismatch")
        seen=set()
        observed=Counter()
        for row in jsonl(e/"textures.jsonl"):
            sid,_,_,_=source(row)
            k=key(row)
            mid,m=members[k]
            for field in ("member_name","member_offset","member_size","member_sha256","magic"):
                if row[field]!=m[field]:
                    raise ValueError("texture member evidence mismatch")
            ordinal=row["ordinal"]
            if type(ordinal)!=int or not 0<=ordinal<m["texture_count"] or (mid,ordinal) in seen:
                raise ValueError("invalid or duplicate texture ordinal")
            seen.add((mid,ordinal))
            if row["width"]<1 or row["height"]<1:
                raise ValueError("invalid texture dimensions")
            tid=identity("texture",mid,ordinal)
            vals=(tid,mid,ordinal,row["name"],row["width"],row["height"],row["format_code"])
            existing=cat.execute("SELECT * FROM native_image_texture WHERE texture_id=?",(tid,)).fetchone()
            if existing and existing[:7]!=vals:
                raise ValueError("conflicting texture evidence")
            status=row["status"]
            observed[status]+=1
            if status=="PNG_STRUCTURE_VERIFIED":
                p=checked_png(root,row)
                rid=identity("asset",tid,"PNG")
                rel=PurePosixPath("SVImageResources",categories[group],row["hash64"],"-".join(map(str,row["member_chain"])),f"{ordinal:05d}.png")
                target=tmp.joinpath(*rel.parts)
                target.parent.mkdir(parents=True,exist_ok=True)
                if target.exists() or existing:
                    raise ValueError("duplicate decoded asset")
                shutil.copyfile(p,target)
                sha=cli.digest(target)
                if sha.upper()!=row["sha256"].upper():
                    raise ValueError("copied PNG changed")
                cat.execute("INSERT INTO asset VALUES(?,?,?,?,?,?,?,?,?)",(rid,"images",categories[group],sid,ordinal,str(rel),sha,"BATCH_PNG","STRUCTURE_VERIFIED"))
                images.execute("INSERT INTO images VALUES(?,?,?,?,?,?,?,?)",(rid,sid,categories[group],row["width"],row["height"],row["format_code"],str(rel),sha))
                cat.execute("INSERT INTO native_image_texture VALUES(?,?,?,?,?,?,?,?,?)",(*vals,status,rid))
                exported+=1
            elif status=="STRUCTURE_PARSED" and group=="ui":
                if existing is None:
                    cat.execute("INSERT INTO native_image_texture VALUES(?,?,?,?,?,?,?,?,?)",(*vals,status,None))
            else:
                raise ValueError("unexpected batch texture status")
        wanted=summary["counts"].get("discovered_textures",0) if group=="ui" else summary["counts"].get("PNG_STRUCTURE_VERIFIED",0)
        if len(seen)!=wanted:
            raise ValueError("batch texture record count mismatch")
    return dict(groups=sorted(groups),exported_images=exported,
                native_members=cat.execute("SELECT COUNT(*) FROM native_image_member").fetchone()[0],
                native_textures=cat.execute("SELECT COUNT(*) FROM native_image_texture").fetchone()[0],
                structure_only_textures=cat.execute("SELECT COUNT(*) FROM native_image_texture WHERE resource_id IS NULL").fetchone()[0],
                pixel_equivalence_proven=False)

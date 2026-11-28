"""Read existing Trinity extraction manifests without modifying original data."""
import re
from . import cli

def inventory(root):
    rows, paths, conflicts = {}, {}, []
    duplicates = 0
    for report, line, raw in cli.source_records(root):
        h = str(raw.get("Hash") or "").upper()
        sha = str(raw.get("Sha256") or "").upper()
        status = str(raw.get("Status") or "UNKNOWN").upper()
        try:
            name = cli.safe_path(raw.get("Name") or "_unknown/" + h + ".bin")
            if not re.fullmatch(r"[0-9A-F]{16}", h):
                raise ValueError("invalid native hash")
            size = raw.get("Size")
            if status == "OK" and (not re.fullmatch(r"[0-9A-F]{64}", sha) or type(size) is not int or size < 0):
                raise ValueError("invalid native SHA256 or size")
        except (ValueError, TypeError) as e:
            conflicts.append(dict(report=report.name, line=line, error=str(e)))
            continue
        row = dict(hash64=h,path=name,sha256=sha,size=size,status=status,pack=raw.get("PackName"),pack_offset=raw.get("PackOffset"),report=report.name,line=line)
        old = rows.get(h)
        if old:
            if old["status"] != "OK" and status == "OK":
                if paths.get(old["path"]) == h:
                    del paths[old["path"]]
            elif old["status"] == "OK" and status != "OK":
                continue
            elif all(row[k] == old[k] for k in ("path","sha256","size","status")):
                duplicates += 1
                continue
            else:
                conflicts.append(dict(hash64=h,error="conflicting records",paths=[old["path"],name]))
                continue
        if name in paths and paths[name] != h:
            conflicts.append(dict(path=name,error="path collision",hashes=[paths[name],h]))
        paths[name] = h
        rows[h] = row
    return rows, conflicts, duplicates

def local_path(root,layer,rel):
    base = root / layer
    p = base / cli.safe_path(rel)
    if not p.resolve().is_relative_to(base.resolve()) or p.is_symlink():
        raise ValueError("unsafe local path")
    return p

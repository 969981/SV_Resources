"""Read-only image classification; filename tokens are not semantic IDs."""
import re
import struct
import zlib
from pathlib import PurePosixPath
from . import cli
from .SVArchiveCore import local_path

def classify(path):
    p = PurePosixPath(path)
    parts = p.parts
    if parts[:2] == ("appli","tex") and len(parts)>2:
        return parts[2]
    if parts[:2] == ("appli","data"):
        return "ui_archive" if p.suffix.lower() in (".arc",".sarc") else "ui_data"
    if parts[:2] == ("pokemon","data"):
        return "pokemon_icons" if "icon" in parts else "pokemon_textures"
    return "other_texture"

def candidate(path, category):
    p = PurePosixPath(path)
    if category == "pokemon_icons":
        m = re.search(r"(pm\d+)_([0-9]+)_([0-9]+)",p.as_posix())
    elif category in ("icon_item","icon_ribbon"):
        m = re.fullmatch(r"(?:item|icon_ribbon)_(\d+)(?:_([a-z]))?",p.stem)
    else:
        return ""
    return ":".join(x for x in m.groups() if x) if m else ""

def png_header(path):
    """Check chunk CRC, structure and dimensions; not pixel equivalence."""
    with path.open("rb") as f:
        if f.read(8)!=b"\x89PNG\r\n\x1a\n":
            raise ValueError("bad PNG signature")
        dimensions = None
        idat = False
        while True:
            header=f.read(8)
            if len(header)!=8:
                raise ValueError("truncated PNG")
            n,k=struct.unpack(">I4s",header)
            if n>128*1024*1024:
                raise ValueError("oversized PNG chunk")
            data,crc=f.read(n),f.read(4)
            if len(data)!=n or len(crc)!=4 or zlib.crc32(k+data)!=int.from_bytes(crc,"big"):
                raise ValueError("bad PNG CRC or length")
            if dimensions is None:
                if k!=b"IHDR" or n!=13:
                    raise ValueError("missing IHDR")
                dimensions=struct.unpack(">II",data[:8])
                if min(dimensions)<=0:
                    raise ValueError("invalid dimensions")
            if k==b"IDAT":
                idat=True
            if k==b"IEND":
                if n or not idat or f.read(1):
                    raise ValueError("invalid PNG ending")
                return dimensions

def inspect(root,row,verify_local):
    path=row["path"]
    category=classify(path)
    token=candidate(path,category)
    r={**row,"category":category,"resource_token":token,"mapping_evidence":"CANDIDATE" if token else "UNKNOWN","textures":[],"texture_count":None,"output_path":"","output_sha256":"","status_image":"MANIFEST_ONLY","error":""}
    if row["status"]!="OK":
        r["status_image"]="EXTRACTION_NOT_OK"
        return r
    if not verify_local:
        return r
    try:
        src=local_path(root,"virtual",path)
        if not src.is_file():
            r["status_image"]="SOURCE_NOT_LOCAL"
            return r
        if src.stat().st_size!=row["size"] or cli.digest(src).upper()!=row["sha256"]:
            raise ValueError("native size or SHA256 mismatch")
        if PurePosixPath(path).suffix.lower()!=".bntx":
            with src.open("rb") as f:
                r["archive_magic"]=f.read(4).hex()
            r["status_image"]="ARCHIVE_REQUIRES_MEMBER_AUDIT"
            return r
        meta=cli.parse_bntx(src.read_bytes())
        r["textures"]=meta["textures"]
        r["texture_count"]=len(meta["textures"])
        if r["texture_count"]!=1:
            r["status_image"]="MULTI_TEXTURE_PENDING"
            return r
        png_rel=str(PurePosixPath(path).with_suffix(".png"))
        png=local_path(root,"converted",png_rel)
        if not png.is_file():
            r["status_image"]="PNG_MISSING"
            return r
        t=meta["textures"][0]
        if png_header(png)!=(t["width"],t["height"]):
            raise ValueError("PNG dimensions differ from BNTX")
        r.update(status_image="PNG_STRUCTURE_VERIFIED",output_path="converted/"+png_rel,output_sha256=cli.digest(png))
    except (OSError,ValueError,struct.error) as e:
        r.update(status_image="FAILED",error=str(e))
    return r

"""Read-only SARC and BNTX member audit; no implicit extraction or pixel claims."""
import argparse
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path
from . import cli
from .SVArchiveCore import inventory,local_path

def digest(b):
    return hashlib.sha256(b).hexdigest().upper()

def bntx(data):
    if len(data)<0x44 or data[:4]!=b"BNTX" or data[0x20:0x24]!=b"NX  ":
        raise ValueError("invalid BNTX header")
    if struct.unpack_from("<H",data,0xc)[0]!=0xfeff or struct.unpack_from("<I",data,0x1c)[0]!=len(data):
        raise ValueError("BNTX size or endian mismatch")
    count,ptr=struct.unpack_from("<IQ",data,0x24)
    if not 0<count<=65536 or ptr<0x20 or ptr+8*count>len(data):
        raise ValueError("invalid BNTX pointer table")
    rows=[]
    seen=set()
    for i in range(count):
        off=struct.unpack_from("<Q",data,ptr+8*i)[0]
        if off in seen or off+0x78>len(data) or data[off:off+4]!=b"BRTI":
            raise ValueError("invalid BRTI pointer")
        seen.add(off)
        fmt=struct.unpack_from("<I",data,off+0x1c)[0]
        w,h,depth,array=struct.unpack_from("<IIII",data,off+0x24)
        mip=struct.unpack_from("<H",data,off+0x16)[0]
        nameptr=struct.unpack_from("<Q",data,off+0x60)[0]
        if not 0<w<=32768 or not 0<h<=32768 or nameptr+2>len(data):
            raise ValueError("invalid BRTI dimensions or name pointer")
        n=struct.unpack_from("<H",data,nameptr)[0]
        if nameptr+2+n>len(data):
            raise ValueError("invalid BRTI name length")
        name=data[nameptr+2:nameptr+2+n].decode("utf-8")
        rows.append(dict(ordinal=i,name=name,brti_offset=off,width=w,height=h,depth=depth,array_count=array,mip_count=mip,format_code=f"0x{fmt:08X}"))
    return rows

def sarc(data,depth=0,base=0):
    if depth>8 or len(data)<0x20 or data[:4]!=b"SARC":
        raise ValueError("invalid SARC header or depth")
    endian={b"\xff\xfe":"<",b"\xfe\xff":">"}.get(bytes(data[6:8]))
    if endian is None:
        raise ValueError("invalid SARC byte order")
    u16=lambda off:struct.unpack_from(endian+"H",data,off)[0]
    u32=lambda off:struct.unpack_from(endian+"I",data,off)[0]
    header=u16(4); total=u32(8); start=u32(12)
    if total!=len(data) or not 0x14<=header<=start<=total or data[header:header+4]!=b"SFAT":
        raise ValueError("invalid SARC bounds")
    fatlen=u16(header+4); count=u16(header+6)
    nodes=header+fatlen; names=nodes+16*count
    if fatlen<12 or names+8>start or data[names:names+4]!=b"SFNT":
        raise ValueError("invalid SFAT/SFNT")
    namebase=names+u16(names+4)
    if namebase<names+8 or namebase>start:
        raise ValueError("invalid SFNT bounds")
    for i in range(count):
        node=nodes+i*16
        namehash,attr,lo,hi=struct.unpack_from(endian+"IIII",data,node)
        if lo>hi or start+hi>total:
            raise ValueError("invalid SARC member bounds")
        if attr>>24:
            n=namebase+4*(attr&0xffffff)
            end=data.find(b"\0",n,start)
            if n>=start or end<0:
                raise ValueError("invalid SARC member name")
            name=data[n:end].decode("utf-8")
        else:
            name=""
        content=data[start+lo:start+hi]
        off=base+start+lo
        magic=content[:4]
        row=dict(member_index=i,name=name,name_hash=f"{namehash:08X}",offset=off,size=len(content),sha256=digest(content),magic=magic.hex(),textures=[])
        if magic==b"BNTX":
            row["textures"]=bntx(content)
        yield row
        if magic==b"SARC":
            for nested in sarc(content,depth+1,off):
                nested["parent_chain"]=[i]+nested.get("parent_chain",[])
                yield nested

def audit(root,out,prefix):
    rows,conflicts,_=inventory(root)
    if conflicts:
        raise ValueError("manifest conflicts")
    out.mkdir(parents=True,exist_ok=True)
    counts=Counter()
    with (out/"ui-members.jsonl").open("w",encoding="utf-8") as f:
        for r in rows.values():
            p=r["path"]
            if not p.startswith(prefix+"/") and p!=prefix:
                continue
            if not p.lower().endswith((".arc",".sarc",".bntx")):
                continue
            src=local_path(root,"virtual",p)
            if not src.is_file():
                counts["SOURCE_NOT_LOCAL"]+=1
                continue
            data=src.read_bytes()
            if r["status"]!="OK" or len(data)!=r["size"] or digest(data)!=r["sha256"]:
                raise ValueError("native source mismatch: "+p)
            try:
                if data[:4]==b"SARC":
                    members=list(sarc(data))
                    counts["SARC"]+=1
                elif data[:4]==b"BNTX":
                    members=[dict(member_index=0,offset=0,size=len(data),sha256=r["sha256"],name=Path(p).name,textures=bntx(data))]
                    counts["BNTX"]+=1
                else:
                    counts["UNSUPPORTED_MAGIC"]+=1
                    f.write(json.dumps(dict(source=p,source_sha256=r["sha256"],status="UNSUPPORTED_MAGIC",magic=data[:4].hex()))+"\n")
                    continue
                for m in members:
                    counts["members"]+=1
                    counts["textures"]+=len(m["textures"])
                    counts["multi_texture_members"]+=int(len(m["textures"])>1)
                    f.write(json.dumps(dict(source=p,source_sha256=r["sha256"],status="STRUCTURE_PARSED",**m),ensure_ascii=False)+"\n")
            except (ValueError,struct.error,UnicodeError) as e:
                counts["FAILED"]+=1
                f.write(json.dumps(dict(source=p,source_sha256=r["sha256"],status="FAILED",error=str(e)))+"\n")
    summary=dict(prefix=prefix,counts=dict(counts),pixel_decode_complete=False)
    (out/"ui-summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--prefix",required=True)
    a=p.parse_args()
    r=audit(a.root,a.out,a.prefix)
    print(json.dumps(r,indent=2))
    return 2 if r["counts"].get("FAILED") else 0
if __name__=="__main__":
    raise SystemExit(main())

"""SV Pokédex selected DrawData consumers: source evidence, not renderer parity."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from .SVNativeImageSelectorAudit import HASHES, segments, write_jsonl
from .SVNativeImageSelectorFocus import BIAS, locate
from .SVNativeIconUIAudit import calls

TARGETS={0x00a4e034,0x00a4e9a0,0x00a4eb30,0x00a4ecdc,0x00a63fb0}
FIELD=re.compile(r"\+\s*0x(622a|61e8|61f0|61f8|6228|64b8)\b",re.I)
CALL=re.compile(r"\b(?:thunk_)?FUN_([0-9a-f]{8})\s*\(",re.I)

def unpack_variant(variant):
    """00A4E9A0/00A4EB30 inverse classification, valid domain 0..7."""
    if not 0<=variant<=7:
        raise ValueError("variant outside 0..7")
    return (1 if variant in (4,5) else 2 if variant in (6,7) else 0, variant&1)

def pack_selection(form,category,flag,extra):
    """00A63FB0, native 32-bit result; labels provisional."""
    return ((form&255)|((category&255)<<8)|((flag&1)<<16)|(extra<<24))&0xffffffff

def run(repo,game,out):
    from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
    base=repo/"Unpack/4.0.0/exefs"/game
    data=(base/(game+".elf")).read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    if digest!=HASHES[game]: raise ValueError("ELF SHA mismatch")
    segs=list(segments(data))
    root=base/"ghidra12.2/c"
    if not root.is_dir(): raise ValueError("missing Ghidra export")
    engine=Cs(CS_ARCH_ARM64,CS_MODE_LITTLE_ENDIAN)
    rows=[]
    refs=[]
    functions=0
    for p in sorted(root.glob("*.c")):
        if not re.fullmatch(r"[0-9a-f]{8}",p.stem,re.I): continue
        functions+=1
        va=int(p.stem,16)
        raw=p.read_bytes()
        lines=raw.decode("utf-8",errors="replace").splitlines()
        matches=[]
        related=[]
        for i,line in enumerate(lines):
            fields=FIELD.findall(line)
            if fields:
                matches.append(dict(line=i+1,offsets=fields,text=line.strip()[:300]))
            hits=[int(m[1],16) for m in CALL.finditer(line) if int(m[1],16) in TARGETS and int(m[1],16)!=va]
            if hits:
                related.append(dict(line=i+1,targets=hits,context=[dict(line=j+1,text=lines[j].strip()[:260]) for j in range(max(0,i-4),min(len(lines),i+20))]))
        if any("622a" in [f.lower() for f in m["offsets"]] for m in matches):
            rows.append(dict(function=va,c_sha256=hashlib.sha256(raw).hexdigest(),matches=matches))
        if related:
            refs.append(dict(function=va,c_sha256=hashlib.sha256(raw).hexdigest(),calls=related))
    branches=[]
    for pc,target,kind,word in calls(data,segs,TARGETS):
        off=locate(segs,pc-BIAS-0x20,0x80)
        branches.append(dict(pc=pc,target=target,kind=kind,word=f"{word:08x}",
            context=[dict(va=i.address,mnemonic=i.mnemonic,operands=i.op_str) for i in engine.disasm(data[off:off+0x80],pc-0x20)]))
    out.mkdir(parents=True,exist_ok=False)
    write_jsonl(out/"drawdata-index-candidates.jsonl",rows)
    write_jsonl(out/"drawdata-display-callers.jsonl",refs)
    write_jsonl(out/"drawdata-display-branches.jsonl",branches)
    (out/"summary.json").write_text(json.dumps(dict(game=game,elf_sha256=digest,scanned_c_functions=functions,
        index_candidates=len(rows),c_caller_functions=len(refs),branch_sites=len(branches),
        runtime_observed=False,texture_binding_confirmed=False),indent=2)+"\n")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path("."))
    p.add_argument("--game",choices=HASHES,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();run(a.repo,a.game,a.out)
if __name__=="__main__":main()

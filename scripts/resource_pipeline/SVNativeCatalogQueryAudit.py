"""Read-only focused native Catalog query chain evidence. No runtime parity claim."""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path
from .SVNativeImageSelectorAudit import HASHES, segments, write_jsonl
from .SVNativeImageSelectorFocus import BIAS, locate, branch
from .SVNativeImageConsumerAudit import LABELS

TARGETS = {0x00a9e0ec,0x013f728c,0x011b00ec,0x011b0254,0x011b0350,0x011b047c,0x01e26330,
           0x00a65ebc,0x014c18bc,0x0214ace8,*LABELS}
GLOBALS = re.compile(r"\b(?:PTR_)?DAT_047d894[08]\b",re.I)
EXPECTED = {
    0x0214acd0: (0xf9400068,0xb9400109,0xf9400021,0xf9400042,0x8b090103,0x14000001),
    0x02b2d8f0: (0xd65f03c0,),
    0x02b2d8f4: (0xf9400008,0xf9000028,0xd65f03c0),
    0x02b2d900: (0xf9400008,0xf9000028,0xd65f03c0),
}

def pack(species,form,gender_raw,flag6=0):
    if not (0<=species<=0xffff and 0<=form<=0xffff and 0<=gender_raw<=2 and flag6 in (0,1)):
        raise ValueError("invalid selector parameters")
    return species | (form<<16) | ((gender_raw==1)<<32) | (flag6<<33)

def fallback_key(species,form,gender_raw,flag6,lookup):
    """Transcription candidate of 011B0350, with injected lookup.
    Not a native implementation of the lookup or special override policy."""
    first=pack(species,form,gender_raw,flag6)
    other=first^0x100000000
    if flag6 and lookup(flag6<<33):
        return 0x200000000
    candidates=[first,other]
    if form:
        candidates.extend((first&0x30000ffff,other&0x30000ffff))
    for key in candidates:
        if lookup(key):
            return key
    return 0x19

def run(repo,game,out):
    base=repo/"Unpack/4.0.0/exefs"/game
    data=(base/(game+".elf")).read_bytes()
    if hashlib.sha256(data).hexdigest()!=HASHES[game]:
        raise ValueError("ELF SHA mismatch")
    segs=list(segments(data))
    croot=base/"ghidra12.2/c"
    if not croot.is_dir():
        raise ValueError("missing Ghidra C")
    windows=[]
    for va in (*LABELS,0x0214ace8):
        size=128 if va==0x0214ace8 else 32
        off=locate(segs,va-BIAS,size)
        words=struct.unpack_from("<"+"I"*(size//4),data,off)
        if va in EXPECTED and words[:len(EXPECTED[va])]!=EXPECTED[va]:
            raise ValueError(f"callback opcode mismatch {va:#x}")
        windows.append(dict(ghidra_va=va,rva=va-BIAS,file_offset=off,words=[f"{w:08x}" for w in words]))
    callers=[]
    entries=[]
    crx=re.compile(r"\bFUN_([0-9a-f]{8})\s*\(",re.I)
    for p in sorted(croot.glob("*.c")):
        if not re.fullmatch(r"[0-9a-fA-F]{8}",p.stem): continue
        va=int(p.stem,16)
        entries.append(va)
        raw=p.read_bytes()
        lines=raw.decode("utf-8",errors="replace").splitlines()
        refs=[]
        for i,line in enumerate(lines,1):
            targets=[int(m.group(1),16) for m in crx.finditer(line) if int(m.group(1),16) in TARGETS and int(m.group(1),16)!=va]
            if targets or GLOBALS.search(line):
                refs.append(dict(line=i,targets=targets,global_reference=bool(GLOBALS.search(line)),excerpt=line.strip()[:200]))
        if refs:
            callers.append(dict(function=va,c_sha256=hashlib.sha256(raw).hexdigest(),refs=refs))
    import bisect
    entries.sort()
    edges=[]
    for s in segs:
        if not s["flags"]&1: continue
        off,size,va=s["offset"],s["size"],s["va"]
        for i,(word,) in enumerate(struct.iter_unpack("<I",memoryview(data)[off:off+size-size%4])):
            pc=va+i*4
            b=branch(word,pc)
            if b and b[0]+BIAS in TARGETS:
                idx=bisect.bisect_right(entries,pc+BIAS)-1
                edges.append(dict(pc_rva=pc,pc_ghidra=pc+BIAS,target=b[0]+BIAS,kind=b[1],word=f"{word:08x}",caller_nearest_entry=entries[idx] if idx>=0 else None))
    out.mkdir(parents=True,exist_ok=False)
    write_jsonl(out/"callback-windows.jsonl",windows)
    write_jsonl(out/"query-callers.jsonl",callers)
    write_jsonl(out/"query-branches.jsonl",edges)
    summary=dict(game=game,elf_sha256=HASHES[game],callback_prefixes_verified=4,
                 global_reference_functions=sum(any(r["global_reference"] for r in c["refs"]) for c in callers),
                 caller_candidates=len(callers),raw_direct_branches=len(edges),
                 ui_callback_bridge_confirmed=False,runtime_observed=False)
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path("."))
    p.add_argument("--game",choices=HASHES,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(a.repo,a.game,a.out)

if __name__=="__main__":
    main()

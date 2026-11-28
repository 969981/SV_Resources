"""Find native resource slot/state writers; candidates need object-identity proof."""
import argparse
import bisect
import hashlib
import json
import re
import struct
from collections import defaultdict
from pathlib import Path
from .SVNativeImageSelectorAudit import HASHES, segments, write_jsonl, signed
from .SVNativeImageSelectorFocus import BIAS, locate

# ARM64 unsigned immediate STR W/X, STP W pair, unscaled STUR W/X.
def store_offsets(word):
    rn=(word>>5)&31
    if rn==31:
        return None
    op=word&0xffc00000
    if op in (0xb9000000,0xf9000000):
        size=4 if op==0xb9000000 else 8
        off=((word>>10)&0xfff)*size
        return rn,tuple(range(off,off+size,4))
    if op==0x29000000:
        off=signed((word>>15)&0x7f,7)*4
        return rn,(off,off+4)
    if word&0xffe00c00 in (0xb8000000,0xf8000000):
        size=4 if word&0xffe00c00==0xb8000000 else 8
        off=signed((word>>12)&0x1ff,9)
        return rn,tuple(range(off,off+size,4))
    return None

def run(repo,game,out):
    from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
    base=repo/"Unpack/4.0.0/exefs"/game
    data=(base/(game+".elf")).read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    if digest!=HASHES[game]: raise ValueError("ELF SHA mismatch")
    segs=list(segments(data))
    root=base/"ghidra12.2/c"
    entries=sorted(int(p.stem,16) for p in root.glob("*.c") if re.fullmatch(r"[0-9a-fA-F]{8}",p.stem))
    if not entries: raise ValueError("missing Ghidra export")
    engine=Cs(CS_ARCH_ARM64,CS_MODE_LITTLE_ENDIAN)
    writes=defaultdict(list)
    for s in segs:
        if not s["flags"]&1: continue
        off,size,va=s["offset"],s["size"],s["va"]
        for i,(word,) in enumerate(struct.iter_unpack("<I",memoryview(data)[off:off+size-size%4])):
            hit=store_offsets(word)
            if not hit: continue
            rn,offsets=hit
            interesting=sorted(set(offsets)&{0xa0,0xa4})
            if not interesting: continue
            pc=va+i*4+BIAS
            idx=bisect.bisect_right(entries,pc)-1
            if idx<0: continue
            writes[entries[idx]].append(dict(pc=pc,base_register=rn,offsets=interesting,word=f"{word:08x}"))
    ranked=[]
    for entry,hits in writes.items():
        p=root/f"{entry:08x}.c"
        raw=p.read_bytes()
        source=raw.decode("utf-8",errors="replace")
        # Typed C assignment evidence only; nearest entry is not a proven function boundary.
        fields=sorted(set(re.findall(r"\+\s*0x(40|60|80|a0|a4|a8|b0|c0|1e4)\b",source,re.I)))
        both=any(0xa0 in h["offsets"] for h in hits) and any(0xa4 in h["offsets"] for h in hits)
        flags=[f for f in ("0x1e4","0x2a0","0x2a8","FUN_010614bc","FUN_02169c28","FUN_014acdd4") if f in source]
        score=3*len(flags)+len(fields)+int(both)*2
        ranked.append(dict(function_nearest_entry=entry,score=score,fields=fields,anchors=flags,
                           both_state_offsets=both,stores=hits,c_sha256=hashlib.sha256(raw).hexdigest()))
    ranked.sort(key=lambda x:(-x["score"],x["function_nearest_entry"]))
    for row in ranked[:80]:
        for h in row["stores"][:16]:
            va=h["pc"]
            try: off=locate(segs,va-BIAS-0x18,0x44)
            except (ValueError,IndexError): continue
            h["context"]=[dict(va=i.address,mnemonic=i.mnemonic,operands=i.op_str) for i in engine.disasm(data[off:off+0x44],va-0x18)]
    out.mkdir(parents=True,exist_ok=False)
    write_jsonl(out/"state-writer-candidates.jsonl",ranked)
    (out/"summary.json").write_text(json.dumps(dict(game=game,elf_sha256=digest,candidates=len(ranked),store_sites=sum(len(r["stores"]) for r in ranked),
        object_identity_confirmed=False,runtime_observed=False,decoder_scope="STR/STUR W/X and STP W offset addressing only; no alias or register tracking"),indent=2)+"\n")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path("."))
    p.add_argument("--game",choices=HASHES,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();run(a.repo,a.game,a.out)
if __name__=="__main__":main()

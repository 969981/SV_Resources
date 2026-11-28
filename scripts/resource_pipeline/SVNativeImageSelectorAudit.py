"""SV-I14–17 read-only selector discovery from SHA-pinned SV 4.0.0 dual ELF.

A string or address reference is a candidate, not a recovered semantic rule.
No ROM bytes or complete decompiled functions are exported.
"""
import argparse
import hashlib
import json
import re
import struct
from collections import Counter, defaultdict
from pathlib import Path

HASHES = {
    "scarlet_main": "53776abb60a9d316b7b5365e0091cb7c971e62ffbf493e4541184f0d955aa79f",
    "violet_main": "84e1e6c1ae3d4122eb736045cda82d075a189c718e9ba024a9fa90ee726f7d30",
}
ANCHORS = {
    "item": r"icon_item|itemdata_array|item_%[0-9]*[du]|ItemIcon|IconName",
    "ribbon": r"icon_ribbon|status_poke_ribbon|RibbonIndex|RibbonId|MarkId|akashi",
    "pokemon": r"poke_resource_table|PokemonIcon|PokeIcon|icon_big|pm%[0-9]*[du]|PokemonResource",
    "variant": r"shiny|is_rare|rare_color|rarecolour|rarecolor|gender_type|sex_type",
}
RX = {k: re.compile(v, re.I) for k,v in ANCHORS.items()}
TEXT = re.compile(rb"[\x20-\x7e]{4,512}\x00")
CALL = re.compile(r"\bFUN_([0-9a-f]{8})\s*\(",re.I)
SYMBOL = re.compile(r"\b(?:PTR_(?:DAT|s|UNK)_|DAT_|UNK_|LAB_|s_[A-Za-z0-9_]*?_)([0-9a-f]{8})\b",re.I)

def segments(data):
    if len(data)<64 or data[:6]!=b"\x7fELF\x02\x01" or struct.unpack_from("<H",data,18)[0]!=183:
        raise ValueError("expected little-endian ELF64 AArch64")
    phoff=struct.unpack_from("<Q",data,32)[0]
    entsize,count=struct.unpack_from("<HH",data,54)
    if entsize<56 or phoff+entsize*count>len(data):
        raise ValueError("invalid ELF program table")
    for i in range(count):
        typ,flags,offset,va,_,size,mem,_=struct.unpack_from("<IIQQQQQQ",data,phoff+i*entsize)
        if typ!=1:
            continue
        if size>mem or offset+size>len(data):
            raise ValueError("invalid ELF load bounds")
        yield dict(offset=offset,va=va,size=size,flags=flags)

def signed(v,bits):
    return v-(1<<bits) if v&(1<<(bits-1)) else v

def adr_target(word,pc):
    opcode=word&0x9f000000
    if opcode not in (0x10000000,0x90000000):
        return None
    imm=signed((((word>>5)&0x7ffff)<<2)|((word>>29)&3),21)
    return ((pc&~0xfff)+(imm<<12) if opcode==0x90000000 else pc+imm,word&31,opcode==0x90000000)

def add_target(word,base,reg):
    # ADD Xd, Xn, #imm, not SUB, ADD W or flag-setting instruction.
    if word&0xff800000!=0x91000000 or ((word>>5)&31)!=reg:
        return None
    return base+(((word>>10)&0xfff)<<(12 if word&(1<<22) else 0))

def collect_strings(data,segs):
    hits=[]
    for s in segs:
        if s["flags"]&1:
            continue
        for m in TEXT.finditer(data,s["offset"],s["offset"]+s["size"]):
            raw=m.group()[:-1].decode("ascii")
            tags=[k for k,rx in RX.items() if rx.search(raw)]
            if not tags:
                continue
            # Record the beginning of the actual matched C string.
            hits.append(dict(va=s["va"]+m.start()-s["offset"],file_offset=m.start(),text=raw,tags=tags))
    return hits

def xrefs(data,segs,strings):
    byva={s["va"]:s for s in strings}
    pages={va&~0xfff for va in byva}
    result=[]
    for s in segs:
        if not s["flags"]&1:
            continue
        off,size,va=s["offset"],s["size"],s["va"]
        code=memoryview(data)[off:off+size-size%4]
        for i,(word,) in enumerate(struct.iter_unpack("<I",code)):
            if word&0x1f000000!=0x10000000:
                continue
            pc=va+i*4
            a=adr_target(word,pc)
            if a is None:
                continue
            target,reg,page=a
            if not page and target in byva:
                result.append(dict(pc=pc,target=target,kind="ADR",word=f"{word:08x}"))
            # Adjacent only: no speculative register propagation across calls.
            elif page and target in pages and (i+2)*4<=len(code):
                nxt=struct.unpack_from("<I",code,(i+1)*4)[0]
                final=add_target(nxt,target,reg)
                if final in byva:
                    result.append(dict(pc=pc,target=final,kind="ADRP_ADD_ADJACENT",word=f"{word:08x}",next_word=f"{nxt:08x}"))
    return result

def scan_c(root,strings,base):
    targets={s["va"]+base:s for s in strings}
    hits=[]
    calls=defaultdict(set)
    files=0
    for p in sorted(root.glob("*.c")):
        if not re.fullmatch(r"[0-9a-fA-F]{8}",p.stem):
            continue
        files+=1
        fn=p.stem.lower()
        raw=p.read_bytes()
        src=raw.decode("utf-8",errors="replace")
        sha=None
        for line_no,line in enumerate(src.splitlines(),1):
            tags={k for k,rx in RX.items() if rx.search(line)}
            refs=[]
            for m in SYMBOL.finditer(line):
                target=targets.get(int(m.group(1),16))
                if target:
                    refs.append(target["va"])
                    tags.update(target["tags"])
            if tags:
                if sha is None:
                    sha=hashlib.sha256(raw).hexdigest()
                hits.append(dict(function=fn,c_file=p.name,c_sha256=sha,line=line_no,tags=sorted(tags),elf_string_vas=sorted(set(refs)),excerpt=line.strip()[:240],status="CANDIDATE"))
        for m in CALL.finditer(src):
            callee=m.group(1).lower()
            if callee!=fn:
                calls[callee].add(fn)
    if not files:
        raise ValueError("no Ghidra C functions")
    anchors={h["function"] for h in hits}
    edges=[]
    for callee in sorted(anchors):
        for caller in sorted(calls.get(callee,())):
            edges.append(dict(caller=caller,callee=callee,depth=1,status="DECOMPILE_CALL_CANDIDATE"))
    return files,hits,edges

def write_jsonl(path,rows):
    with path.open("w",encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n")

def run(repo,game,out):
    base=repo/"Unpack/4.0.0/exefs"/game
    elf=base/(game+".elf")
    data=elf.read_bytes()
    sha=hashlib.sha256(data).hexdigest()
    if sha!=HASHES[game]:
        raise ValueError("ELF SHA256 mismatch")
    segs=list(segments(data))
    strings=collect_strings(data,segs)
    refs=xrefs(data,segs,strings)
    # Existing repository Ghidra convention is main RVA + 0x00100000.
    # Apply as candidate transform; retain raw ELF VA independently.
    bias=0x01000000
    files,hits,edges=scan_c(base/"ghidra12.2/c",strings,bias)
    out.mkdir(parents=True,exist_ok=False)
    write_jsonl(out/"strings.jsonl",strings)
    write_jsonl(out/"arm64-xrefs.jsonl",refs)
    write_jsonl(out/"ghidra-hits.jsonl",hits)
    write_jsonl(out/"caller-candidates.jsonl",edges)
    summary=dict(game=game,elf_sha256=sha,elf_size=len(data),ghidra_c_files=files,
                 ghidra_bias_candidate=bias,string_count=len(strings),arm64_reference_count=len(refs),
                 ghidra_hit_count=len(hits),candidate_functions=len({h["function"] for h in hits}),
                 caller_edges=len(edges),string_tags=dict(Counter(t for h in strings for t in h["tags"])),
                 ghidra_tags=dict(Counter(t for h in hits for t in h["tags"])),
                 confirmed_selector_rules=0,pkhex_mappings_confirmed=0,status="CANDIDATE_SCAN")
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary,indent=2),flush=True)
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path("."))
    p.add_argument("--game",choices=HASHES,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(a.repo,a.game,a.out)

if __name__=="__main__":
    main()

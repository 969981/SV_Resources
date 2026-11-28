"""SV Catalog / UikitPokeIcon bridge discovery, bounded static evidence only."""
import argparse
import hashlib
import json
import re
import struct
from collections import Counter
from pathlib import Path
from .SVNativeImageSelectorAudit import HASHES, segments, write_jsonl
from .SVNativeImageSelectorFocus import BIAS, locate, branch

# Ghidra VAs, not raw ELF RVAs.
LABELS = (0x0214acd0,0x02b2d8f0,0x02b2d8f4,0x02b2d900)
GROUPS = {
    "catalog_global": r"\b(?:PTR_)?DAT_047d894[08]\b",
    "uikit_registry_global": r"\b(?:PTR_)?DAT_047dd0(?:08|10)\b",
    "uikit_callback": r"\b(?:LAB|FUN|DAT)_(?:0214acd0|02b2d8f0|02b2d8f4|02b2d900)\b",
    "uikit_hash": r"\b0x954d3547f9414e35\b",
    "catalog_key": r"(?:<<\s*(?:0x20|32)\b|>>\s*(?:0x20|32)\b)",
    "icon_field": r"(?:\+\s*0x(?:138|140|148|150)\b|\[\s*0x2[789a]\s*\])",
    "catalog_copy": r"\bFUN_0115b23c\s*\(",
    "catalog_construct": r"\bFUN_01159c50\s*\(",
    "path_builder": r"\bFUN_01159bb0\s*\(",
}
RX = {k:re.compile(v,re.I) for k,v in GROUPS.items()}
FOCUS = {0x0176d574,0x0176d6d0,0x01159c50,0x0115b23c,0x0115a7d0,0x01159bb0,*LABELS}

def scan_c(croot):
    rows=[]
    for p in sorted(croot.glob("*.c")):
        if not re.fullmatch(r"[0-9a-fA-F]{8}",p.stem):
            continue
        raw=p.read_bytes()
        lines=raw.decode("utf-8",errors="replace").splitlines()
        groups={k:[i for i,l in enumerate(lines,1) if rx.search(l)] for k,rx in RX.items()}
        groups={k:v for k,v in groups.items() if v}
        strong=set(groups)-{"catalog_key","icon_field"}
        if not strong and not {"catalog_key","icon_field"}<=groups.keys():
            continue
        hits=sorted({i for v in groups.values() for i in v})
        rows.append(dict(function=p.stem,c_sha256=hashlib.sha256(raw).hexdigest(),
                         groups=groups,excerpts=[dict(line=i,text=lines[i-1].strip()[:220]) for i in hits[:30]],
                         status="DECOMPILE_CANDIDATE"))
    return rows

def run(repo,game,out):
    base=repo/"Unpack/4.0.0/exefs"/game
    data=(base/(game+".elf")).read_bytes()
    if hashlib.sha256(data).hexdigest()!=HASHES[game]:
        raise ValueError("ELF SHA mismatch")
    segs=list(segments(data))
    croot=base/"ghidra12.2/c"
    if not croot.is_dir():
        raise ValueError("missing Ghidra C")
    labels=[]
    for va in LABELS:
        rva=va-BIAS
        if not any(s["flags"]&1 and s["va"]<=rva and rva+32<=s["va"]+s["size"] for s in segs):
            raise ValueError("label not in executable PT_LOAD")
        offset=locate(segs,rva,32)
        words=struct.unpack_from("<8I",data,offset)
        labels.append(dict(ghidra_va=va,rva=rva,file_offset=offset,
                           words=[f"{w:08x}" for w in words],
                           first_branch=branch(words[0],rva),status="RAW_CODE_WINDOW_NOT_FUNCTION_BOUNDARY"))
    rows=scan_c(croot)
    edges=[]
    for s in segs:
        if not s["flags"]&1: continue
        off,size,va=s["offset"],s["size"],s["va"]
        for i,(word,) in enumerate(struct.iter_unpack("<I",memoryview(data)[off:off+size-size%4])):
            pc=va+i*4
            b=branch(word,pc)
            if b and b[0]+BIAS in FOCUS:
                edges.append(dict(pc_rva=pc,pc_ghidra=pc+BIAS,callee=b[0]+BIAS,kind=b[1],word=f"{word:08x}"))
    out.mkdir(parents=True,exist_ok=False)
    write_jsonl(out/"callback-code-windows.jsonl",labels)
    write_jsonl(out/"consumer-candidates.jsonl",rows)
    write_jsonl(out/"direct-branches.jsonl",edges)
    summary=dict(game=game,elf_sha256=HASHES[game],callback_windows=len(labels),
                 candidates=len(rows),groups=dict(Counter(k for r in rows for k in r["groups"])),
                 direct_branches=len(edges),bridge_confirmed=False)
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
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

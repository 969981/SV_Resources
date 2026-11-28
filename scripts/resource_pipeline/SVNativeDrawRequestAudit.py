"""Bounded SV icon request/DrawData consumer evidence. Read-only static audit."""
import argparse
import hashlib
import json
import re
import struct
from collections import Counter
from pathlib import Path
from .SVNativeImageSelectorAudit import HASHES, segments, write_jsonl
from .SVNativeImageSelectorFocus import BIAS, locate
from .SVNativeIconUIAudit import calls

CALLBACK = 0x0214ace8
LIMIT = 0x1a00
TARGETS = {0x010614bc,0x02169b78,0x02169c28,0x014acdd4,0x0181e6b8,
           0x01dc1b80,0x011a6b30,0x00a655bc,0x00a65480,0x00a4dbbc,
           0x00a6608c,0x00a65d24}
CALL = re.compile(r"\b(?:thunk_)?FUN_([0-9a-f]{8})\s*\(",re.I)
FIELD = re.compile(r"\b([a-zA-Z_][a-zA-Z_0-9]*)\s*\+\s*0x(40|60|80|a0|a4|1e4)\b",re.I)

def field_candidates(lines):
    """Co-occurrence on the same named decompiler variable, not proven aliases."""
    fields={}
    for i,line in enumerate(lines,1):
        for m in FIELD.finditer(line):
            fields.setdefault(m[1],{}).setdefault(m[2].lower(),[]).append(i)
    return {v:f for v,f in fields.items() if "40" in f and
            ("a0" in f or "a4" in f) and len(f)>=3}

def reachable(region, start):
    pending=[start]
    visited=set()
    edges=[]
    while pending:
        pc=pending.pop()
        if pc in visited or pc not in region:
            continue
        visited.add(pc)
        row=region[pc]
        m=row["mnemonic"]
        target=row.get("branch_target")
        if m in ("ret","eret","br","brk","udf"):
            if m=="br": edges.append(dict(source=pc,target=None,kind=m,followed=False))
            continue
        if m in ("bl","blr"):
            edges.append(dict(source=pc,target=target,kind=m,followed=False))
            successors=[pc+4]
        elif m=="b":
            successors=[target]
        elif target is not None:
            successors=[target,pc+4]
        else:
            successors=[pc+4]
        for dest in successors:
            inside=dest in region
            edges.append(dict(source=pc,target=dest,kind="flow",followed=inside))
            if inside and dest not in visited:
                pending.append(dest)
    return visited,edges

def run(repo,game,out):
    from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
    from capstone.arm64 import ARM64_OP_IMM
    base=repo/"Unpack/4.0.0/exefs"/game
    data=(base/(game+".elf")).read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    if digest!=HASHES[game]: raise ValueError("ELF SHA mismatch")
    segs=list(segments(data))
    croot=base/"ghidra12.2/c"
    if not croot.is_dir(): raise ValueError("missing Ghidra C")
    engine=Cs(CS_ARCH_ARM64,CS_MODE_LITTLE_ENDIAN)
    engine.detail=True
    def decode(va,size):
        off=locate(segs,va-BIAS,size)
        # Independent 4-byte decoding preserves later valid words after gaps.
        rows=[]
        for i in range(0,size,4):
            ins=next(engine.disasm(data[off+i:off+i+4],va+i),None)
            if ins is None: continue
            row=dict(va=ins.address,word=ins.bytes.hex(),mnemonic=ins.mnemonic,operands=ins.op_str)
            if ins.mnemonic in ("b","bl","cbz","cbnz","tbz","tbnz") or ins.mnemonic.startswith("b."):
                if ins.operands and ins.operands[-1].type==ARM64_OP_IMM:
                    row["branch_target"]=ins.operands[-1].imm
            rows.append(row)
        return rows
    region={r["va"]:r for r in decode(CALLBACK,LIMIT)}
    visited,edges=reachable(region,CALLBACK)
    # Index C callers once; expand only one additional hop from direct targets.
    index={}
    candidates=[]
    texts={}
    for p in sorted(croot.glob("*.c")):
        if not re.fullmatch(r"[0-9a-fA-F]{8}",p.stem): continue
        va=int(p.stem,16)
        raw=p.read_bytes()
        lines=raw.decode("utf-8",errors="replace").splitlines()
        refs={}
        for i,line in enumerate(lines,1):
            for m in CALL.finditer(line):
                target=int(m[1],16)
                if target!=va: refs.setdefault(target,[]).append(i)
        for target,linenos in refs.items():
            index.setdefault(target,[]).append((va,linenos))
        fields=field_candidates(lines)
        if fields:
            candidates.append(dict(function=va,c_sha256=hashlib.sha256(raw).hexdigest(),
                same_variable_offsets=fields,status="C_TEXT_CANDIDATE_NOT_OBJECT_IDENTITY"))
    first={va for t in TARGETS for va,_ in index.get(t,[])}
    # No unbounded graph expansion; indirect callers remain unresolved.
    expanded=TARGETS|first
    refs=[]
    for target in sorted(expanded):
        for va,linenos in index.get(target,[]):
            p=croot/f"{va:08x}.c"
            raw=p.read_bytes()
            lines=raw.decode("utf-8",errors="replace").splitlines()
            for i in linenos:
                refs.append(dict(function=va,target=target,depth=1 if target in TARGETS else 2,
                    c_sha256=hashlib.sha256(raw).hexdigest(),line=i,
                    context=[dict(line=j+1,text=lines[j].strip()[:240]) for j in range(max(0,i-5),min(len(lines),i+15))]))
    branch_rows=[]
    for pc,target,kind,word in calls(data,segs,TARGETS):
        branch_rows.append(dict(pc=pc,target=target,kind=kind,word=f"{word:08x}",context=decode(pc-0x20,0x80)))
    out.mkdir(parents=True,exist_ok=False)
    write_jsonl(out/"callback-reachable-instructions.jsonl",[region[pc] for pc in sorted(visited)])
    write_jsonl(out/"callback-cfg-edges.jsonl",edges)
    write_jsonl(out/"request-field-candidates.jsonl",candidates)
    write_jsonl(out/"draw-request-callers.jsonl",refs)
    write_jsonl(out/"draw-request-branches.jsonl",branch_rows)
    summary=dict(game=game,elf_sha256=digest,callback_region_bytes=LIMIT,
                 callback_reachable_instructions=len(visited),
                 callback_unfollowed_edges=sum(not e["followed"] for e in edges),
                 direct_c_callers=len(first),c_reference_rows=len(refs),field_candidates=len(candidates),
                 raw_branches_by_target={f"{k:08x}":v for k,v in sorted(Counter(r["target"] for r in branch_rows).items())},
                 runtime_observed=False,texture_binding_confirmed=False)
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path("."))
    p.add_argument("--game",choices=HASHES,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(a.repo,a.game,a.out)
if __name__=="__main__": main()

"""Focused SV-N02–06 direct branch / catalog field evidence.
Requires SHA-pinned originals; no complete code is redistributed.
"""
import argparse
import hashlib
import json
import re
import struct
from collections import defaultdict
from pathlib import Path
from .SVNativeImageSelectorAudit import HASHES, segments, signed, adr_target, add_target, write_jsonl

BIAS = 0x100000
FOCUS = {
    0x00a2bd98:"startup_catalog", 0x011554ac:"catalog_init",
    0x01157e38:"catalog_builder", 0x01156fb0:"icon_segment_setter",
    0x01159bb0:"path_lookup", 0x0115709c:"special_key_table",
    0x0115b23c:"special_entry_copy", 0x01769f14:"uikit_registration",
    0x0176acdc:"uikit_pokeicon_registration", 0x0176d374:"uikit_hash_insert",
    0x0176d574:"uikit_node_constructor",
    0x02112f54:"item_table_init", 0x00dc5c18:"generic_resource_load",
    0x014a67a4:"box_pane_init", 0x014a6cfc:"box_pane_2digits",
    0x014a6df4:"box_pane_3digits", 0x01343c78:"string_handle",
}
ANCHORS = {
    0x0092c640:0x03ae2517, 0x013a6d28:0x03b91e14,
    0x013a6d70:0x03adb5ad, 0x013a6e20:0x03b77659,
    0x013a6e68:0x03b3b899, 0x0166a234:0x03adc721,
    0x02012f84:0x03ad55c1, 0x02013004:0x03b85c37,
}

def branch(word,pc):
    op=word&0xfc000000
    if op not in (0x94000000,0x14000000):
        return None
    return pc+(signed(word&0x03ffffff,26)<<2), "BL" if op==0x94000000 else "B"

def locate(segs,va,size=4):
    for s in segs:
        if s["va"]<=va and va+size<=s["va"]+s["size"]:
            return s["offset"]+va-s["va"]
    raise ValueError(f"unmapped VA {va:#x}")

def run(repo,game,out):
    base=repo/"Unpack/4.0.0/exefs"/game
    data=(base/(game+".elf")).read_bytes()
    if hashlib.sha256(data).hexdigest()!=HASHES[game]:
        raise ValueError("ELF SHA256 mismatch")
    segs=list(segments(data))
    croot=base/"ghidra12.2/c"
    entries=sorted(int(p.stem,16)-BIAS for p in croot.glob("*.c")
                   if re.fullmatch(r"[0-9a-fA-F]{8}",p.stem))
    if not entries:
        raise ValueError("no Ghidra entries")
    import bisect
    def owner(va):
        i=bisect.bisect_right(entries,va)-1
        return entries[i]+BIAS if i>=0 else None
    anchors=[]
    for pc,target in ANCHORS.items():
        off=locate(segs,pc,8)
        w,n=struct.unpack_from("<II",data,off)
        a=adr_target(w,pc)
        actual=add_target(n,a[0],a[1]) if a and a[2] else None
        if actual!=target:
            raise ValueError(f"anchor mismatch {pc:#x}")
        anchors.append(dict(rva=pc,ghidra_va=pc+BIAS,target_rva=target,
                            owner_nearest_entry=owner(pc),words=[f"{w:08x}",f"{n:08x}"]))
    edges=[]
    for s in segs:
        if not s["flags"]&1:
            continue
        off,size,va=s["offset"],s["size"],s["va"]
        for i,(word,) in enumerate(struct.iter_unpack("<I",memoryview(data)[off:off+size-size%4])):
            pc=va+i*4
            b=branch(word,pc)
            if b is None or b[0]+BIAS not in FOCUS:
                continue
            target,kind=b
            fn=owner(pc)
            edges.append(dict(pc_rva=pc,pc_ghidra=pc+BIAS,callee=target+BIAS,
                              caller_nearest_entry=fn,kind=kind,word=f"{word:08x}",
                              status="RAW_BRANCH_TARGET_VERIFIED_CALLER_BOUNDARY_CANDIDATE"))
    # Include decompiler corroboration for the actual caller, but not a whole function.
    for row in edges:
        fn=row["caller_nearest_entry"]
        if fn is None:
            continue
        path=croot/f"{fn:08x}.c"
        if not path.is_file():
            continue
        raw=path.read_bytes()
        rx=re.compile(rf"\bFUN_{row['callee']:08x}\s*\(",re.I)
        lines=[i for i,l in enumerate(raw.decode("utf-8",errors="replace").splitlines(),1) if rx.search(l)]
        if lines:
            row.update(c_file=path.name,c_sha256=hashlib.sha256(raw).hexdigest(),c_call_lines=lines)
    # Selected semantic claims are intentionally limited to decompiler evidence.
    c=(croot/"01157e38.c").read_bytes()
    lines=c.decode("utf-8",errors="replace").splitlines()
    markers={"species_form_pack":"uVar38 = uVar38 | uVar21 << 0x10",
             "gender_bit_pack":"local_434 & 1) << 0x20",
             "icon_segment_field":"param_1 + 400",
             "icon_path_write":"plVar30[0x28] = (long)puVar40",
             "icon_hash_write":"plVar30[0x27] = lVar37"}
    evidence=[]
    for tag,needle in markers.items():
        found=[i for i,l in enumerate(lines,1) if needle in l]
        if not found:
            raise ValueError("expected catalog marker missing: "+tag)
        evidence.append(dict(tag=tag,function="01157e38",c_sha256=hashlib.sha256(c).hexdigest(),lines=found,status="DECOMPILE_FIELD_EVIDENCE"))
    out.mkdir(parents=True,exist_ok=False)
    write_jsonl(out/"anchor-proof.jsonl",anchors)
    write_jsonl(out/"direct-branches.jsonl",edges)
    write_jsonl(out/"catalog-field-evidence.jsonl",evidence)
    summary=dict(game=game,elf_sha256=HASHES[game],verified_anchors=len(anchors),ghidra_bias=BIAS,
                 direct_branch_count=len(edges),corroborated_call_sites=sum("c_call_lines" in e for e in edges),
                 by_target={f"{k:08x}":{"label":v,"branches":sum(e["callee"]==k for e in edges)} for k,v in FOCUS.items()},
                 field_evidence_count=len(evidence),selector_runtime_observed=False)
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

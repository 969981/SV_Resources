"""SV icon UI consumer disassembly. Static evidence only, no live memory changes."""
import argparse
import hashlib
import json
import re
import struct
from collections import Counter
from pathlib import Path
from .SVNativeImageSelectorAudit import HASHES, segments, write_jsonl
from .SVNativeImageSelectorFocus import BIAS, branch, locate

TARGETS = (0x0214ace8, 0x00a65ebc, 0x013f728c, 0x00a9e0ec, 0x00f51454)
CALLBACK = 0x0214ace8

def display_index_candidate(personal_code, gender_raw, both_keys_exist, flag):
    """Transcribe 00A65EBC without assuming the index is a texture ordinal."""
    low = flag & 1
    if personal_code == 1:
        return 2 + low
    if personal_code == 3:
        return 6 + low
    if gender_raw == 0 and both_keys_exist:
        return 2 + low
    if (gender_raw == 1 and both_keys_exist) or personal_code == 2:
        return 4 + low
    return low

def calls(data, segs, targets):
    for s in segs:
        if not s["flags"] & 1:
            continue
        off, size, va = s["offset"], s["size"], s["va"]
        for i, (word,) in enumerate(struct.iter_unpack("<I", memoryview(data)[off:off+size-size%4])):
            pc = va+i*4
            b = branch(word, pc)
            if b and b[0]+BIAS in targets:
                yield pc+BIAS, b[0]+BIAS, b[1], word

def run(repo, game, out):
    from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
    from capstone.arm64 import ARM64_OP_IMM
    base = repo/"Unpack/4.0.0/exefs"/game
    data = (base/(game+".elf")).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != HASHES[game]:
        raise ValueError("ELF SHA mismatch")
    segs = list(segments(data))
    croot = base/"ghidra12.2/c"
    if not croot.is_dir():
        raise ValueError("missing Ghidra export")
    engine = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    engine.detail = True
    def window(va, size):
        off = locate(segs, va-BIAS, size)
        insns = []
        for ins in engine.disasm(data[off:off+size], va):
            row = dict(va=ins.address, word=ins.bytes.hex(), mnemonic=ins.mnemonic, operands=ins.op_str)
            if (ins.mnemonic in ("b", "bl", "cbz", "cbnz", "tbz", "tbnz") or ins.mnemonic.startswith("b.")):
                if ins.operands and ins.operands[-1].type == ARM64_OP_IMM:
                    row["branch_target"] = ins.operands[-1].imm
            insns.append(row)
        return insns
    # Bounded windows are not claims of function boundaries or execution.
    callback = window(CALLBACK, 0x200)
    edges = []
    for pc, target, kind, word in calls(data,segs,set(TARGETS)):
        edges.append(dict(pc=pc,target=target,kind=kind,word=f"{word:08x}",
                          context=window(pc-0x20,0x64)))
    rx = re.compile(r"\b(?:thunk_)?FUN_("+"|".join(f"{t:08x}" for t in TARGETS)+r")\s*\(",re.I)
    references = []
    for p in sorted(croot.glob("*.c")):
        if not re.fullmatch(r"[0-9a-fA-F]{8}",p.stem):
            continue
        raw = p.read_bytes()
        lines = raw.decode("utf-8",errors="replace").splitlines()
        for i,line in enumerate(lines):
            hits = [m.group(1) for m in rx.finditer(line) if int(m.group(1),16)!=int(p.stem,16)]
            if hits:
                references.append(dict(function=p.stem,c_sha256=hashlib.sha256(raw).hexdigest(),
                                       line=i+1,targets=hits,
                                       context=[dict(line=j+1,text=lines[j].strip()[:240]) for j in range(max(0,i-4),min(len(lines),i+12))]))
    out.mkdir(parents=True,exist_ok=False)
    write_jsonl(out/"callback-disassembly.jsonl",callback)
    write_jsonl(out/"getter-callsite-disassembly.jsonl",edges)
    write_jsonl(out/"getter-c-consumers.jsonl",references)
    summary=dict(game=game,elf_sha256=digest,callback_window_instructions=len(callback),
                 direct_calls_by_target={f"{k:08x}":v for k,v in sorted(Counter(e["target"] for e in edges).items())},
                 candidate_c_functions=sorted({r["function"] for r in references}),
                 callback_branch_candidates=[dict(pc=i["va"],target=i["branch_target"],kind=i["mnemonic"]) for i in callback if "branch_target" in i],
                 runtime_parity=False,texture_ordinal_confirmed=False)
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

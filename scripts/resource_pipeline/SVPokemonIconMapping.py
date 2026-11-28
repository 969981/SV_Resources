"""Re-decode pinned native catalog, resolve exact manifest paths, preserve raw gender.

No assumption that raw gender is PKHeX gender or that an icon is shiny.
Big icon siblings are candidates until native selector evidence is available.
"""
import argparse
import csv
import json
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
from collections import Counter
from . import cli, schema_flatbuffers
from .SVArchiveCore import inventory,local_path

CATALOG="pokemon/catalog/catalog/poke_resource_table.trpmcatalog"
SCHEMA="resources/trpmcatalog.fbs"

def resolve(entries,paths):
    results=[]
    for i,e in enumerate(entries):
        s=e["species_info"]
        ids=[s.get(k,0) for k in ("species","form","gender")]
        if any(type(x)!=int or x<0 for x in ids):
            raise ValueError("invalid native species info")
        for field,role in (("icon_path","icon"),("model_path","model"),("material_table_path","material"),("config_path","config")):
            value=e.get(field)
            if not value:
                continue
            parts=PurePosixPath(cli.safe_path(value)).parts
            if len(parts)!=3:
                raise ValueError("unexpected Pokemon catalog path: "+value)
            rel="pokemon/data/"+"/".join(parts[:2]+(("icon",) if role=="icon" else ())+parts[2:])
            def append(p,kind,level):
                src=paths.get(p)
                results.append(dict(ordinal=i,species_id=ids[0],form_id=ids[1],gender_raw=ids[2],role=kind,catalog_path=value,source_path=p,hash64=src["hash64"] if src else "",sha256=src["sha256"] if src else "",evidence=level if src and src["status"]=="OK" else "UNRESOLVED"))
            append(rel,role,"NATIVE_CATALOG_REFERENCE")
            if role=="icon":
                big=str(PurePosixPath(rel).with_suffix(""))+"_big.bntx"
                if big in paths:
                    append(big,"icon_big","CANDIDATE_SIBLING")
    return results

def run(root,out,flatc="flatc"):
    rows,conflicts,_=inventory(root)
    if conflicts:
        raise ValueError("native manifest conflicts")
    paths={r["path"]:r for r in rows.values()}
    rec=paths[CATALOG]
    src=local_path(root,"virtual",CATALOG)
    if rec["status"]!="OK" or cli.digest(src)!=rec["sha256"] or src.stat().st_size!=rec["size"]:
        raise ValueError("catalog native SHA or size mismatch")
    schema=schema_flatbuffers.SCHEMA_ROOT/SCHEMA
    good,why=schema_flatbuffers.verify_flatbuffer_table(src)
    if not good:
        raise ValueError(why)
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([flatc,"--json","--strict-json","--raw-binary","-o",d,str(schema),"--",str(src)],check=True,timeout=60)
        data=json.loads((Path(d)/(src.stem+".json")).read_text("utf-8"))
    entries=data["table"]
    if not entries:
        raise ValueError("empty catalog")
    result=resolve(entries,paths)
    out.mkdir(parents=True,exist_ok=True)
    with (out/"PokemonIconMapping.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(result[0]))
        w.writeheader();w.writerows(result)
    summary=dict(catalog_source=CATALOG,catalog_sha256=rec["sha256"],schema=SCHEMA,schema_sha256=cli.digest(schema),catalog_version=data.get("version"),entries=len(entries),unique_species=len({x["species_info"].get("species",0) for x in entries}),counts=dict(Counter(x["role"]+":"+x["evidence"] for x in result)),shiny_mapping_complete=False,gender_semantics_proven=False)
    (out/"pokemon-catalog-summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--flatc",default="flatc")
    a=p.parse_args()
    print(json.dumps(run(a.root,a.out,a.flatc),indent=2))
if __name__=="__main__":
    main()

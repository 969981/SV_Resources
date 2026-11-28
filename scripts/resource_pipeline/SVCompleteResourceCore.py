"""Build a new, local-only SVCompleteResources snapshot from the audited source.

V1 exports verified standalone PNGs, and indexes every native manifest entry.
Model, map geometry, Pokemon and localization domain schemas are reserved,
not fabricated. Filename tokens remain candidates. No originals are modified.
"""
import argparse
import csv
import hashlib
import json
import shutil
import sqlite3
import tempfile
from collections import Counter
from pathlib import Path, PurePosixPath
from .SVArchiveCore import inventory, local_path
from .SVImageResourceCore import inspect
from . import cli

VERSION="4.0.0"
EDITION="Violet"
SCHEMA=1
LAYOUT={
    "SVImageResources":"pokemon/icons pokemon/portraits pokemon/normal pokemon/shiny items balls types tera_types moves ribbons marks markings badges status characters clothing hairstyles accessories ingredients sandwiches meals picnic phone_cases emotes photo_frames pokedex/paldea pokedex/kitakami pokedex/blueberry books logos maps illustrations tutorials languages ui atlases".split(),
    "SVModelResources":"pokemon characters clothing balls items buildings environment animations skeletons materials textures effects".split(),
    "SVMapResources":"world/paldea world/kitakami world/blueberry world/area_zero wild_zones dungeons interiors terrarium minimap locations spawn_points raid_points outbreak_points item_points collision navmesh geojson tiles".split(),
    "SVResourceDatabase":[]
}
CATEGORIES={
    "pokemon_icons":"pokemon/icons","pokemon_textures":"pokemon/textures",
    "icon_item":"items","icon_ribbon":"ribbons","icon_type":"types",
    "icon_type_gem":"tera_types","icon_type_gem_1c":"tera_types",
    "waza_thum":"moves","icon_sick":"status","chara_m":"characters",
    "chara_s":"characters","btl_dan_icon_chara":"characters",
    "emote_field":"emotes","emote_photo":"emotes","photomode_deco":"photo_frames",
    "photomode_deco_s":"photo_frames","restaurant_menu":"meals","picnic_menu":"picnic",
    "pokedex_capture_thum":"pokedex/paldea","pokedex_capture_thum_dlc1":"pokedex/kitakami",
    "pokedex_capture_thum_dlc2":"pokedex/blueberry","original_book_pic":"books",
    "logo_brand":"logos","tips_pic":"tutorials"
}

def dump(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")

def identity(kind,*parts):
    return "sv:"+kind+":"+hashlib.sha256(json.dumps([VERSION,EDITION,*parts],separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def category(raw):
    if raw.startswith("ymap_"):
        return "maps"
    return CATEGORIES.get(raw,"ui" if raw!="other_texture" else "textures")

def connect(path,domain):
    conn=sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
    conn.executemany("INSERT INTO metadata VALUES(?,?)",[
        ("schema_version",str(SCHEMA)),("game","SV"),("source_version",VERSION),
        ("source_edition",EDITION),("domain",domain)])
    return conn

CATALOG_SQL="""
CREATE TABLE native_resource(
 source_id TEXT PRIMARY KEY,hash64 TEXT UNIQUE NOT NULL,source_path TEXT NOT NULL,
 sha256 TEXT NOT NULL,size_bytes INTEGER,pack_name TEXT,pack_offset INTEGER,
 extraction_status TEXT NOT NULL,evidence_report TEXT NOT NULL,evidence_line INTEGER NOT NULL);
CREATE INDEX native_path ON native_resource(source_path);
CREATE TABLE asset(
 resource_id TEXT PRIMARY KEY,domain TEXT NOT NULL,category TEXT NOT NULL,
 source_id TEXT NOT NULL REFERENCES native_resource(source_id),
 member_index INTEGER NOT NULL,output_path TEXT UNIQUE NOT NULL,output_sha256 TEXT NOT NULL,
 derivation_kind TEXT NOT NULL,evidence_level TEXT NOT NULL);
CREATE INDEX asset_source ON asset(source_id);
CREATE TABLE business_mapping(
 resource_id TEXT NOT NULL REFERENCES asset(resource_id),namespace TEXT NOT NULL,
 business_id TEXT NOT NULL,evidence_level TEXT NOT NULL CHECK(evidence_level IN ('CANDIDATE','CONFIRMED')),
 evidence_ref TEXT NOT NULL,PRIMARY KEY(resource_id,namespace,business_id));
CREATE INDEX business_lookup ON business_mapping(namespace,business_id,evidence_level);
CREATE TABLE image_audit(source_id TEXT PRIMARY KEY REFERENCES native_resource(source_id),
 category TEXT NOT NULL,status TEXT NOT NULL,texture_count INTEGER,error TEXT NOT NULL);
"""
DOMAIN_SQL={
 "images":"CREATE TABLE images(resource_id TEXT PRIMARY KEY,source_id TEXT NOT NULL,category TEXT NOT NULL,width INTEGER,height INTEGER,format_code TEXT,output_path TEXT NOT NULL,output_sha256 TEXT NOT NULL);",
 "models":"CREATE TABLE models(resource_id TEXT PRIMARY KEY,source_id TEXT NOT NULL,output_path TEXT NOT NULL,output_sha256 TEXT NOT NULL);",
 "maps":"CREATE TABLE maps(resource_id TEXT PRIMARY KEY,source_id TEXT NOT NULL,output_path TEXT NOT NULL,output_sha256 TEXT NOT NULL);",
 "pokemon":"CREATE TABLE pokemon(resource_id TEXT NOT NULL,species_id INTEGER NOT NULL,form_id INTEGER NOT NULL,gender TEXT NOT NULL,shiny INTEGER NOT NULL,evidence_ref TEXT NOT NULL,PRIMARY KEY(resource_id,species_id,form_id,gender,shiny));",
 "localization":"CREATE TABLE localization(resource_id TEXT NOT NULL,language TEXT NOT NULL,message_key TEXT NOT NULL,text TEXT NOT NULL,evidence_ref TEXT NOT NULL,PRIMARY KEY(resource_id,language,message_key));"
}

def attach_native_mappings(root,dbroot,dbs,flatc):
    """Import newly re-decoded catalog references and candidate item mappings."""
    from . import SVPokemonIconMapping, SVItemIconMapping
    psummary=SVPokemonIconMapping.run(root,dbroot,flatc)
    isummary=SVItemIconMapping.run(root,dbroot,flatc)
    cat=dbs["catalog"]
    pok=dbs["pokemon"]
    cat.execute("""CREATE TABLE source_mapping(
        source_id TEXT NOT NULL REFERENCES native_resource(source_id),
        namespace TEXT NOT NULL,business_id TEXT NOT NULL,
        evidence_level TEXT NOT NULL,evidence_ref TEXT NOT NULL,
        PRIMARY KEY(source_id,namespace,business_id,evidence_ref))""")
    cat.execute("CREATE INDEX source_business_lookup ON source_mapping(namespace,business_id,evidence_level)")
    pok.execute("""CREATE TABLE native_pokemon_catalog(
        ordinal INTEGER NOT NULL,species_id INTEGER NOT NULL,form_id INTEGER NOT NULL,
        gender_raw INTEGER NOT NULL,role TEXT NOT NULL,source_id TEXT,source_path TEXT NOT NULL,
        evidence TEXT NOT NULL,PRIMARY KEY(ordinal,role))""")
    def insert(row,namespace,bid,evidence_ref):
        found=cat.execute("SELECT source_id FROM native_resource WHERE source_path=? AND hash64=? AND sha256=? AND extraction_status='OK'",(row["source_path"],row["hash64"],row["sha256"])).fetchone()
        if not found:
            return None
        sid=found[0]
        level="CONFIRMED" if row["evidence"] in ("NATIVE_CATALOG_REFERENCE","NATIVE_ITEM_ICON_REFERENCE") else "CANDIDATE"
        cat.execute("INSERT OR IGNORE INTO source_mapping VALUES(?,?,?,?,?)",(sid,namespace,bid,level,evidence_ref))
        # Source-level references cannot identify individual atlas members.
        batch_table=cat.execute("SELECT 1 FROM sqlite_master WHERE name='native_image_texture'").fetchone()
        if batch_table:
            assets=cat.execute("""SELECT a.resource_id FROM asset a JOIN native_image_texture t USING(resource_id)
                JOIN native_image_member m USING(member_id)
                WHERE a.source_id=? AND m.member_chain='[0]' AND m.member_offset=0
                  AND m.member_size=(SELECT size_bytes FROM native_resource WHERE source_id=?)
                  AND m.texture_count=1 AND m.magic='424e5458'""",(sid,sid)).fetchall()
        else:
            assets=cat.execute("SELECT resource_id FROM asset WHERE source_id=?",(sid,)).fetchall()
        for (rid,) in assets:
            cat.execute("INSERT OR IGNORE INTO business_mapping VALUES(?,?,?,?,?)",(rid,namespace,bid,level,evidence_ref))
        return sid
    with (dbroot/"PokemonIconMapping.csv").open(encoding="utf-8",newline="") as f:
        for r in csv.DictReader(f):
            key=":".join(r[k] for k in ("species_id","form_id","gender_raw"))
            ref=psummary["catalog_source"]+"#"+r["ordinal"]+"@"+psummary["catalog_sha256"]
            sid=insert(r,"sv.native_pokemon."+r["role"],key,ref)
            pok.execute("INSERT INTO native_pokemon_catalog VALUES(?,?,?,?,?,?,?,?)",(int(r["ordinal"]),int(r["species_id"]),int(r["form_id"]),int(r["gender_raw"]),r["role"],sid,r["source_path"],r["evidence"]))
    with (dbroot/"ItemIconMapping.csv").open(encoding="utf-8",newline="") as f:
        for r in csv.DictReader(f):
            insert(r,"sv.native_item_id",r["item_id"],isummary["source"]+"#"+r["item_id"]+"@"+isummary["source_sha256"])
    return {"source_mappings":cat.execute("SELECT COUNT(*) FROM source_mapping").fetchone()[0],
            "confirmed_source_mappings":cat.execute("SELECT COUNT(*) FROM source_mapping WHERE evidence_level='CONFIRMED'").fetchone()[0],
            "confirmed_business_mappings":cat.execute("SELECT COUNT(*) FROM business_mapping WHERE evidence_level='CONFIRMED'").fetchone()[0],
            "pokemon":psummary,"items":isummary}

def build(root,out,expected=None,prefixes=(),metadata_only=False,native_mappings=False,flatc="flatc",batch_roots=()):
    root,out=root.resolve(),out.resolve()
    if out==root or out.is_relative_to(root) or root.is_relative_to(out):
        raise ValueError("output must be disjoint from source tree")
    if out.exists():
        raise FileExistsError("choose a new output directory; no overwrite")
    rows,conflicts,duplicates=inventory(root)
    if not rows or conflicts:
        raise ValueError("empty or conflicting native manifest")
    if expected is not None and (len(rows)!=expected or any(r["status"]!="OK" for r in rows.values())):
        raise ValueError("native inventory does not match expected count/status")
    out.parent.mkdir(parents=True,exist_ok=True)
    tmp=Path(tempfile.mkdtemp(prefix=".sv-complete-",dir=out.parent))
    dbs={}
    try:
        for module,folders in LAYOUT.items():
            (tmp/module).mkdir()
            for folder in folders:
                (tmp/module/folder).mkdir(parents=True,exist_ok=True)
        dbroot=tmp/"SVResourceDatabase"
        catalog=dbs["catalog"]=connect(dbroot/"catalog.sqlite","catalog")
        catalog.executescript(CATALOG_SQL)
        for domain,sql in DOMAIN_SQL.items():
            dbs[domain]=connect(dbroot/(domain+".sqlite"),domain)
            dbs[domain].executescript(sql)
        statuses=Counter()
        categories=Counter()
        exported=0
        with (dbroot/"inventory.csv").open("w",encoding="utf-8",newline="") as f:
            writer=csv.writer(f)
            writer.writerow(["source_id","hash64","source_path","sha256","size_bytes","pack_name","pack_offset","status"])
            for row in sorted(rows.values(),key=lambda r:r["hash64"]):
                source_id=identity("source",row["hash64"])
                data=(source_id,row["hash64"],row["path"],row["sha256"],row["size"],row["pack"],row["pack_offset"],row["status"])
                writer.writerow(data)
                catalog.execute("INSERT INTO native_resource VALUES(?,?,?,?,?,?,?,?,?,?)",(*data,row["report"],row["line"]))
                p=PurePosixPath(row["path"])
                ext=p.suffix.lower()
                if ext!=".bntx" and not (p.parts[:2]==("appli","data") and ext in (".arc",".sarc")):
                    continue
                selected=not batch_roots and not metadata_only and (not prefixes or any(row["path"]==x or row["path"].startswith(x+"/") for x in prefixes))
                r=inspect(root,row,selected)
                cat=category(r["category"])
                status=r["status_image"]
                statuses[status]+=1
                categories[(cat,status)]+=1
                catalog.execute("INSERT INTO image_audit VALUES(?,?,?,?,?)",(source_id,cat,status,r["texture_count"],r["error"]))
                if status=="FAILED":
                    raise ValueError("image audit failed: "+row["path"]+": "+r["error"])
                if status!="PNG_STRUCTURE_VERIFIED":
                    continue
                resource_id=identity("asset",source_id,"PNG",0)
                rel=PurePosixPath("SVImageResources",cat,*p.with_suffix(".png").parts)
                target=tmp.joinpath(*rel.parts)
                target.parent.mkdir(parents=True,exist_ok=True)
                if target.exists():
                    raise ValueError("output path collision: "+str(rel))
                src=local_path(root,"converted",str(p.with_suffix(".png")))
                shutil.copyfile(src,target)
                sha=cli.digest(target)
                if sha!=r["output_sha256"]:
                    raise ValueError("PNG changed during export")
                tex=r["textures"][0]
                catalog.execute("INSERT INTO asset VALUES(?,?,?,?,?,?,?,?,?)",(resource_id,"images",cat,source_id,0,str(rel),sha,"CONVERTED_PNG","STRUCTURE_VERIFIED"))
                dbs["images"].execute("INSERT INTO images VALUES(?,?,?,?,?,?,?,?)",(resource_id,source_id,cat,tex["width"],tex["height"],tex["format_code"],str(rel),sha))
                if r["resource_token"]:
                    catalog.execute("INSERT INTO business_mapping VALUES(?,?,?,?,?)",(resource_id,"sv.native_filename_token."+r["category"],r["resource_token"],"CANDIDATE",row["path"]))
                exported+=1
        with (dbroot/"category-summary.csv").open("w",encoding="utf-8",newline="") as f:
            w=csv.writer(f);w.writerow(["category","status","count"])
            w.writerows((cat,status,count) for (cat,status),count in sorted(categories.items()))
        batch_summary=None
        if batch_roots:
            from .SVImageBatchCatalog import import_batches
            batch_summary=import_batches(tmp,dbs,batch_roots,identity)
            exported+=batch_summary["exported_images"]
        mapping_summary=attach_native_mappings(root,dbroot,dbs,flatc) if native_mappings else None
        for conn in dbs.values():
            if conn.execute("PRAGMA integrity_check").fetchone()[0]!="ok" or conn.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("database integrity failed")
            conn.commit()
        # Cross-file join validation: no separate domain database may invent an asset.
        catalog.execute("ATTACH DATABASE ? AS image_domain",(str(dbroot/"images.sqlite"),))
        mismatch=catalog.execute("""SELECT COUNT(*) FROM asset a LEFT JOIN image_domain.images i USING(resource_id)
            WHERE a.domain='images' AND (i.resource_id IS NULL OR i.source_id!=a.source_id OR i.output_sha256!=a.output_sha256 OR i.output_path!=a.output_path)""").fetchone()[0]
        if mismatch or catalog.execute("SELECT COUNT(*) FROM image_domain.images").fetchone()[0]!=exported:
            raise ValueError("cross-domain catalog mismatch")
        catalog.execute("DETACH DATABASE image_domain")
        for conn in dbs.values():
            conn.close()
        dbs.clear()
        summary=dict(game="SV",source_version=VERSION,source_edition=EDITION,schema_version=SCHEMA,native_count=len(rows),expected_native=expected,duplicate_records=duplicates,native_manifest_complete=expected is not None and len(rows)==expected,image_status=dict(statuses),exported_images=exported,confirmed_business_mappings=0,scope=list(prefixes),metadata_only=metadata_only,pixel_equivalence_proven=False,complete=False,domains={"images":"PARTIAL","models":"PLANNED","maps":"PLANNED","pokemon":"PLANNED","localization":"PLANNED"})
        if batch_summary:
            summary["batch_import"]=batch_summary
        if mapping_summary:
            summary["native_mapping_summary"]=mapping_summary
            summary["confirmed_business_mappings"]=mapping_summary["confirmed_business_mappings"]
            summary["domains"]["pokemon"]="PARTIAL"
        dump(dbroot/"summary.json",summary)
        for module in ("SVImageResources","SVModelResources","SVMapResources"):
            dump(tmp/module/"manifest.json",dict(schema_version=SCHEMA,game="SV",source_version=VERSION,source_edition=EDITION,status="PARTIAL" if module=="SVImageResources" else "PLANNED",asset_count=exported if module=="SVImageResources" else 0,catalog="../SVResourceDatabase/catalog.sqlite"))
        dump(tmp/"manifest.json",summary)
        (tmp/"README.md").write_text("# SVCompleteResources\n\nGenerated partial snapshot. Read SVResourceDatabase/summary.json and catalog.sqlite. Only audited standalone PNGs are exported; empty planned modules are not complete.\n",encoding="utf-8")
        if out.exists():
            raise FileExistsError("output appeared during build")
        tmp.rename(out)
        return summary
    finally:
        for conn in dbs.values():
            conn.close()
        if tmp.exists():
            shutil.rmtree(tmp)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--expected-native",type=int)
    p.add_argument("--prefix",action="append",default=[])
    p.add_argument("--metadata-only",action="store_true")
    p.add_argument("--native-mappings",action="store_true")
    p.add_argument("--flatc",default="flatc")
    p.add_argument("--batch-root",type=Path,action="append",default=[])
    a=p.parse_args()
    print(json.dumps(build(a.root,a.out,a.expected_native,a.prefix,a.metadata_only,a.native_mappings,a.flatc,a.batch_root),ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()

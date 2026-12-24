"""Append the unpacked December 23 contribution to a separate v0.3.0 data copy."""
import argparse
from collections import Counter
import csv
import json
import lzma
from pathlib import Path
import shutil

from import_recovery import Shards
from integrate_v03 import choose
from hmec.core import digest, file_hash, iter_records, read_json, require, write_json
from hmec.rays import APPLY, canonical, transform_graph

FOLDERS = ("type1112/new-facets", "other-22/new-facets", "three-left/new-facets",
           "few-right/new-facets", "other-22/new-facets-unbalanced", "conjecture/new-facets",
           "rays/new-facets", "few-right/crosswalk-facets")
FACET_KEYS = ("family", "normal", "normal_sha256", "id", "latex", "source_id",
              "S5_orbit_size", "S5_stabilizer_order", "fixed_sigma_orbit_size", "evidence_status")
COLLECTIONS = ("facets", "maps", "rank-certificates")


def read_lines(path):
    with path.open() as stream:
        yield from map(json.loads, stream)


def append_writer(base, name, offset):
    writer = Shards(name, base, offset)
    writer.index = read_json(base / (name + ".json"))["shards"]
    return writer


def finish(writer):
    writer.flush()
    index = writer.base / (writer.name + ".json")
    old = read_json(index)
    old.update(shards=writer.index, records=sum(s["records"] for s in writer.index))
    write_json(index, old)


def orient_rays(stage, table):
    base = stage / "data/n=5"
    models = list(iter_records(stage, "ray-graphs"))
    rays = list(iter_records(stage, "rays"))
    require(len(rays) == len(models) == 28471, "ray census")
    codes = sorted({code for ids, out in table.values() for code in [*ids, out]})
    existing = list(iter_records(stage, "graph-ray-links"))
    refs = {120*l["ray_record"] + l["permutation"]: i for i, l in enumerate(existing)}
    vectors = [g["vector_numerators"] for g in iter_records(stage, "graphs")]
    require(len(refs) == len(vectors) == len(existing) == 5402, "old basis census")
    by_vector = {tuple(APPLY[l["permutation"]](rays[l["ray_record"]]["vector"])): i
                 for i,l in enumerate(existing)}
    links = append_writer(base, "graph-ray-links", len(existing))
    graphs = append_writer(base, "graphs", len(vectors))
    for code in codes:
        if code in refs:
            continue
        i, k = divmod(code, 120)
        require(0 <= i < len(rays), "ray code")
        v = APPLY[k](rays[i]["vector"])
        if v in by_vector:
            refs[code] = by_vector[v]
            continue
        scale = models[i]["edge_weight_denominator"]
        graph = transform_graph(models[i], k, scale)
        sha = digest(graph)
        key = "G-" + sha[:24]
        refs[code] = by_vector[v] = len(vectors)
        vectors.append([scale*x for x in v])
        links.add(dict(id=key, ray_record=i, ray_id=rays[i]["id"], permutation=k, scale=scale))
        graphs.add(dict(graph, id=key, model_sha256=sha, vector_denominator=1,
                        vector_numerators=vectors[-1]))
    finish(links)
    return refs, vectors, graphs, {r["id"] for r in rays}


def build(previous, package, stage):
    require(previous.resolve() != stage.resolve() and not (stage / "data").exists(),
            "provide a fresh output directory, not the public database")
    source = previous / "data/n=5"
    base = stage / "data/n=5"
    before = read_json(source / "catalogue.json")
    require(before["total_source_accepted_orbits"] == 73668 and
            before["extreme_rays"]["orbits"] == 27892, "expected v0.3.0")
    shutil.copytree(source, base)
    drop = package / "rays/dropin/data/n=5"
    # Import data only. The earlier import receipts, software and proof scopes stay intact.
    names = {"rays","ray-graphs","ray-hmeis","graphs","graph-ray-links","rank-certificates"}
    for fam in before["family_counts"]:
        names.update(fam+"/"+s for s in ("rank-certificates","graph-realizations"))
    for name in sorted(names):
        idx = drop / (name+".json")
        if not idx.exists():
            continue
        for s in read_json(idx).get("shards", []):
            path = idx.parent / s["path"]
            target = base / idx.parent.relative_to(drop) / s["path"]
            require(target.resolve().is_relative_to(base.resolve()) and path.resolve().is_relative_to(drop.resolve()),
                    "shard path")
            if path.exists():
                shutil.copyfile(path, target)
            require(file_hash(target) == s["sha256"], "input shard integrity")
        shutil.copyfile(idx,base/(name+".json"))
    for name in ("rays","ray-graphs","ray-hmeis","graph-ray-links"):
        rows = iter_records(stage,name)
        require(all(next(rows)==r for r in iter_records(previous,name)), "changed prefix: "+name)
    repaired = 0
    for a,b in zip(iter_records(previous,"rank-certificates"),iter_records(stage,"rank-certificates"),strict=True):
        require(a["id"]==b["id"] and min(b["saturated_refs"])>=0, "old ray coverage")
        if min(a["saturated_refs"])<0:
            require(set(t for t in a["saturated_refs"] if t>=0).issubset(b["saturated_refs"]), "lost ray")
            repaired+=1
        else:
            require(a==b,"unexpected rank change")
    require(repaired==1147, "old repairs")

    csv_path = package / "rays/new-facet-rays.csv.xz"
    table = {}
    with lzma.open(csv_path,"rt") as stream:
        for row in csv.DictReader(stream):
            ids = list(map(int,row["rays"].split()))
            key = row["facet_id"]
            require(key not in table and len(ids)==int(row["rank"]), "ray table binding")
            table[key] = ids,int(row["outside_ray"])
    require(len(table)==52881, "addition count")
    refs, vectors, graphs, ray_ids = orient_rays(stage, table)
    pool = {g["id"]:g for g in iter_records(previous,"graphs")}
    for name in FOLDERS:
        for g in read_lines(package/name/"graphs.jsonl"):
            require(pool.setdefault(g["id"],g)==g, "conflicting graph")
    fallback = {}
    distribution = Counter({50:73668})
    exceptions = []
    crosswalk = []
    offset = 73668
    catalogue = read_json(drop / "catalogue.json")
    for family, folders in (("type1112",FOLDERS[:2]),("others",FOLDERS[1:])):
        dest = base/family
        summary = read_json(dest/"summary.json")
        scope = read_json(dest/"graph-realizations.json")
        used = set(scope["ray_instances"])
        require(not scope["fallback_graphs"],"base still contains fallbacks")
        writers = [append_writer(dest,x,offset) for x in COLLECTIONS]
        first = offset
        with (dest/"expressions.tex").open("a") as tex:
            for folder in folders:
                files = [read_lines(package/folder/(x+".jsonl")) for x in ("facets","maps","ranks")]
                for raw,m,r in zip(*files,strict=True):
                    if raw["family"]!=family:
                        continue
                    f = {k:raw[k] for k in FACET_KEYS}
                    key = f["id"]
                    require(key==m["id"]==r["id"],"addition binding")
                    f.update(number=offset,map_record=offset,rank_record=offset)
                    if not raw["bell_balanced"]:
                        exceptions.append(key)
                        f["bell_balanced"]=False
                    if folder==FOLDERS[-1]:
                        crosswalk.append(key)
                    codes,out = table.pop(key)
                    basis = [refs[t] for t in codes]
                    n = len(basis)
                    distribution[n]+=1
                    if n<50:
                        # Reuse a shared graph first, then add only rank-increasing witnesses.
                        models = [pool[k] for k in r["saturated_graph_ids"]]
                        models.sort(key=lambda g:(g["id"] not in fallback,len(g["edges"]),g["id"]))
                        pivots = choose([vectors[i] for i in basis]+[g["vector_numerators"] for g in models])
                        require(len(pivots)==50 and pivots[:n]==list(range(n)), "basis completion: "+key)
                        for j in pivots[n:]:
                            g=models[j-n]
                            if g["id"] not in fallback:
                                require(canonical(g["vector_numerators"])[0]["id"] not in ray_ids,
                                        "available ray skipped")
                                fallback[g["id"]]=-1-len(vectors)-len(fallback)
                                graphs.add(g)
                            basis.append(fallback[g["id"]])
                    used.update([*basis,refs[out]])
                    rank = dict(id=key,saturated_refs=basis,outside_ref=refs[out],
                                rank_prime=1000003,required_rank=50)
                    for writer,rec in zip(writers,(f,m,rank)):
                        writer.add(rec)
                    tex.write(f["latex"]+" % "+key+" "+f["evidence_status"]+"\n")
                    offset+=1
                print(folder,family,offset,flush=True)
        for writer in writers:
            finish(writer)
        ranges = summary.setdefault("global_ranges_inclusive",[[summary["first_global_record"],
                    summary["first_global_record"]+summary["source_accepted_orbits"]-1]])
        if ranges[-1][1]+1==first:
            ranges[-1][1]=offset-1
        else:
            ranges.append([first,offset-1])
        total = before["family_counts"][family]+offset-first
        summary.update(source_accepted_orbits=total,portable_rank50_certificates=total)
        write_json(dest/"summary.json",summary)
        scope.update(ray_instances=sorted(i for i in used if i>=0),fallback_graphs=sorted(-1-i for i in used if i<0))
        write_json(dest/"graph-realizations.json",scope)
        catalogue["family_counts"][family]=catalogue["portable_rank50_certificates"][family]=total
    finish(graphs)
    require(not table and offset==126549 and len(exceptions)==5 and len(crosswalk)==7, "addition census")
    for name in COLLECTIONS:
        filename=name+".json"
        index=read_json(base/filename)
        shards=[dict(s,path=fam+"/"+s["path"]) for fam in catalogue["family_counts"]
                for s in read_json(base/fam/filename)["shards"]]
        index.update(records=offset,shards=sorted(shards,key=lambda s:s["first_record"]))
        write_json(base/filename,index)
    stats = {str(k):v for k,v in sorted(distribution.items())}
    catalogue.update(total_source_accepted_orbits=offset,unique_graphs=graphs.count,
                     saturated_ray_counts=stats,bell_balanced_orbits=offset-len(exceptions))
    catalogue["extreme_rays"]["facet_graph_links"]=len(vectors)
    require(catalogue["type1112_complete_subclass"]==before["type1112_complete_subclass"],"scope")
    write_json(base/"catalogue.json",catalogue)
    receipt=dict(baseline="v0.3.0",first_new_facet=73668,added_facets=52881,new_discoveries=52874,
                 crosswalk_facets=crosswalk,non_bell_balanced=exceptions,first_new_ray=27892,
                 added_rays=579,old_bases_completed=repaired,ray_instances=len(vectors),
                 distinct_fallback_graphs=len(fallback),saturated_ray_counts=stats,
                 table_sha256=file_hash(csv_path),importer_sha256=file_hash(Path(__file__)),
                 inputs={str(p.relative_to(package)):file_hash(p) for name in FOLDERS
                         for p in sorted((package/name).glob("*.jsonl"))})
    (stage/"audit").mkdir(exist_ok=True)
    write_json(stage/"audit/V04_IMPORT.json",receipt)
    print(catalogue)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("previous","package","stage"):
        parser.add_argument(arg,type=Path)
    build(**vars(parser.parse_args()))

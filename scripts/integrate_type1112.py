#!/usr/bin/env python3
"""One-time migration after the original ray import. Inputs stay read-only."""
import argparse
import collections
import json
import math
from pathlib import Path
import shutil
import tempfile

from import_recovery import ROOT, Shards
from hmec.core import digest, file_hash, iter_records, read_json, require, write_json
from hmec.rays import APPLY, canonical
from hmec.witnesses import ENCODING, WitnessIndex

BASE = ROOT / "data/n=5"
T = "type1112"
PORTABLE = "PORTABLE_RANK50_CERTIFICATE"
ZIP_SHA = "748e3ca49102be29a45fef7c6bafdb18d1e73062f009e17b95f34746c5d17779"
FAMILIES = ("single_Q_702", "type32", "type221", T, "others")


def lines(path):
    with path.open() as stream:
        yield from map(json.loads, stream)


def graphs(src, dest):
    original = list(iter_records(ROOT, "graphs"))
    extra = {}
    for group in ("new-facets", "repairs-275"):
        for g in lines(src / group / "graphs.jsonl"):
            require(extra.setdefault(g["id"], g) == g, "inconsistent cross-submission graph")
    require(len(extra) == 538 and not (extra.keys() & {g["id"] for g in original}), "new graph census")
    rays = {r["id"]: r for r in iter_records(ROOT, "rays")}
    pool, links = Shards("graphs", dest), Shards("graph-ray-links", dest)
    for g in original + [extra[k] for k in sorted(extra)]:
        pool.add(g)
        v = g["vector_numerators"]
        key = canonical(v)[0]["id"]
        if key in rays:
            r = rays[key]
            d = math.gcd(*v)
            k = next(k for k, f in enumerate(APPLY) if [x*d for x in f(r["vector"])] == v)
            links.add({"id": g["id"], "ray_id": key, "ray_record": r["graph_record"],
                       "permutation": k, "scale": d})
    pool.close()
    links.close()
    return WitnessIndex(dest.parents[1])


def compact(row, index):
    ids = row["saturated_graph_ids"]
    require(len(set(ids)) == len(ids) == 50 and row["outside_graph_id"] not in ids, "rank basis")
    return {**{k: v for k, v in row.items() if k not in ("saturated_graph_ids", "outside_graph_id")},
            "saturated_refs": [index.by_id[g] for g in ids], "outside_ref": index.by_id[row["outside_graph_id"]]}


def stage(audit, temp):
    dest = temp / "data/n=5"
    old = read_json(BASE / "catalogue.json")
    require(old["total_source_accepted_orbits"] == 61343 and old["extreme_rays"]["orbits"] == 13709,
            "need pre-migration catalogue")
    replay = read_json(audit / "REPLAY.json")
    require(replay["status"] == "PASS" and replay["zip_checked"] and replay["zip_sha256"] == ZIP_SHA, "audit")
    for k, sha in replay["public_indices_sha256"].items():
        require(file_hash(ROOT / k) == sha, "baseline changed: " + k)
    for k, sha in replay["input_sha256"].items():
        require(file_hash(audit / k) == sha, "submission changed: " + k)
    before = read_json(ROOT / "audit/VERIFY_ALL.json")
    require(before["status"] == "PASS" and before["rays"]["passed"] == 13709, "baseline replay")
    for name, sha in before["input_index_sha256"].items():
        p = BASE / (name + ".json")
        require(file_hash(p) == sha, "index: " + name)
        for s in read_json(p)["shards"]:
            require(file_hash(p.parent / s["path"]) == s["sha256"], "source shard")
    src = audit / "HMEC5-type1112"
    index = graphs(src, dest)
    repair = {name: {r["id"]:r for r in lines(src / "repairs-275" / (name + ".jsonl"))}
              for name in ("facets", "maps", "ranks")}
    partial, used, seen = {}, set(), set()
    builders = {}
    for family in FAMILIES:
        start = read_json(BASE / family / "summary.json")["first_global_record"]
        builders[family] = Shards("rank-certificates", dest / family, start)
    start = builders[T].first_record
    fw, mw = (Shards(n, dest / T, start) for n in ("facets", "maps"))
    tex = ["% One source-accepted orbit representative per line; evidence status is explicit."]
    family_refs = collections.defaultdict(set)

    def append(f, m, r):
        k, family = f["id"], f["family"]
        require(k == m["id"] == r["id"] and k not in seen, "binding: " + k)
        seen.add(k)
        if family == T:
            fw.add(f)
            mw.add(m)
            tex.append(f["latex"] + " % " + k + " " + PORTABLE)
        record = compact(r, index)
        builders[family].add(record)
        family_refs[family].update([*record["saturated_refs"], record["outside_ref"]])

    for f, m, r in zip(*(iter_records(ROOT, n) for n in ("facets", "maps", "rank-certificates")), strict=True):
        k = f["id"]
        if f["evidence_status"] != PORTABLE:
            sub = repair["facets"][k]
            prev = r["saturated_graph_ids"]
            require(f["family"] == T and f["normal"] == sub["normal"] and f["source_id"] == sub["source_id"]
                    and f["number"] == sub["supplied_number"] and m == repair["maps"][k], "repair source")
            partial[k] = [r["historical_certificate_record"], len(prev), digest(prev)]
            r = repair["ranks"][k]
            require(r["saturated_graph_ids"][:len(prev)] == prev, "old proof not preserved")
            f["evidence_status"] = PORTABLE
            r["source"] = "repairs-275"
        append(f, m, r)
    require(all(set(d) == partial.keys() for d in repair.values()) and len(partial) == 275, "repair coverage")
    # Append after 'others', leaving every existing global row (including map pointers) intact.
    for writer in (fw, mw, builders[T]):
        writer.flush()
    first = len(seen)
    for i, (f, m, r) in enumerate(zip(*(lines(src / "new-facets" / (n + ".jsonl"))
                                           for n in ("facets", "maps", "ranks")), strict=True), first):
        for field in ("formula", "orbit_key", "negative", "positive", "comparison", "bell_balanced",
                      "non_lift", "terminals"):
            f.pop(field)
        f.update(number=i, map_record=i, rank_record=i)
        r["source"] = "new-facets"
        append(f, m, r)
    require(len(seen) == 73286 and len(tex) == 16088, "target size")
    (dest / T / "expressions.tex").write_text("\n".join(tex) + "\n")
    for writer in (fw, mw, *builders.values()):
        writer.close()
        p = writer.base / (writer.name + ".json")
        local = read_json(p)
        if writer.base.name == T:
            for s in local["shards"]:
                if s["first_record"] >= start + 4144:
                    s["first_record"] += 6835
        if writer.name == "rank-certificates":
            local["reference_encoding"] = ENCODING
        write_json(p, local)
    for name in ("facets", "maps", "rank-certificates"):
        merged = {"format":"hmec-jsonl-gzip-v1", "records":len(seen), "shards":[]}
        if name == "rank-certificates":
            merged["reference_encoding"] = ENCODING
        for family in FAMILIES:
            directory = dest if family == T or name == "rank-certificates" else BASE
            shards = read_json(directory / family / (name + ".json"))["shards"]
            merged["shards"].extend({**s, "path": family + "/" + s["path"]} for s in shards)
        merged["shards"].sort(key=lambda s:s["first_record"])
        write_json(dest / (name + ".json"), merged)
    for family, refs in family_refs.items():
        used.update(refs)
        write_json(dest / family / "graph-realizations.json",
                   {"reference_encoding": ENCODING, "rank_bindings": "rank-certificates.json",
                    "ray_index":"../rays.json", "ray_graph_index":"../ray-graphs.json",
                    "ray_links":"../graph-ray-links.json", "shared_graph_index":"../graphs.json",
                    "ray_instances":sorted(i for i in refs if i>=0),
                    "fallback_graphs":sorted(-i-1 for i in refs if i<0)})
    require(used == set(index.by_id.values()), "unreferenced graph")
    scope = {"max_distinct_rhs_terms":10,"orbits":371,"by_rhs":{"7":1,"8":8,"9":52,"10":310},
             "proof":"type1112/through-10/PROOF.md"}
    summary = read_json(BASE / T / "summary.json")
    summary.update(source_accepted_orbits=16087, portable_rank50_certificates=16087,
                   historical_theorems_not_replayed=0, complete_subclass=scope,
                   global_ranges_inclusive=[[50364,54507],[61343,73285]])
    write_json(dest / T / "summary.json", summary)
    del old["new_source_accepted_orbits"]
    old.update(total_source_accepted_orbits=len(seen), unique_graphs=len(index.graphs),
               rank_reference_encoding=ENCODING, type1112_complete_subclass=scope)
    old["family_counts"][T] = old["portable_rank50_certificates"][T] = 16087
    old["historical_theorems_not_replayed"][T] = 0
    old["extreme_rays"]["facet_graph_links"] = len(index.links)
    write_json(dest / "catalogue.json", old)
    target = dest / T / "through-10"
    for p in (src / "complete-through-10").rglob("*"):
        if p.is_file() and p.suffix in (".xz", ".json", ".jsonl", ".csv", ".md"):
            q = target / p.relative_to(src / "complete-through-10")
            q.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p,q)
    receipt = {"archive_sha256":ZIP_SHA, "baseline_commit":replay["commit"],
               "source":src.name,"importer_sha256":file_hash(Path(__file__)),
               "audit_sha256":file_hash(audit / "REPLAY.json"),
               "input_sha256":replay["input_sha256"], "previous_indices":before["input_index_sha256"],
               "new_orbits":11943, "repaired_orbits":len(partial), "new_graph_models":538,
               "repair_fields":["historical_record","old_basis_size","old_basis_ids_sha256"],
               "repairs":partial, "ray_instance_count":len(index.links)}
    write_json(temp/"audit/TYPE1112_IMPORT.json",receipt)
    print(old)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("audit", type=Path, help="directory containing the independently replayed submission")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT / "audit") as directory:
        temp = Path(directory)
        stage(args.audit, temp)
        for path in sorted(temp.rglob("*")):
            if path.is_file():
                target = ROOT / path.relative_to(temp)
                target.parent.mkdir(parents=True,exist_ok=True)
                path.replace(target)

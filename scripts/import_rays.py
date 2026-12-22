#!/usr/bin/env python3
"""Read-only import from the F385/F702 union; build fresh dual bases, not old row numbers."""
import argparse
from collections import Counter
from functools import lru_cache
import itertools
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from import_recovery import ROOT, Shards
from hmec.core import (PARTITIONS, exact_cut, file_hash, iter_records, read_json, require,
                       modular_rank, verify_map, write_json)
from hmec.rays import (APPLY, FROM_LEGACY, LEGACY, PULLBACK, canonical, decode_hmei, model_kind,
                       normalize, transform_graph)


def domain(left):
    return [list(x) for x in itertools.product(*(range(max(PARTITIONS[j]) + 1) for j in left))]


def elementary(normal):
    # For one unit output, distinct input points already cost at least one.
    left = [i for i, x in enumerate(normal) if x > 0]
    points = domain(left)
    maps = []
    for j, x in enumerate(normal):
        if x >= 0:
            continue
        pins = {tuple(PARTITIONS[i][a] for i in left): PARTITIONS[j][a] for a in range(5)}
        maps.append({"rho": j, "weight": [-x, 1], "assignment": [pins.get(tuple(p), 0) for p in points]})
    return {"left": left, "domain": points, "maps": maps}


def lifted(record, grouping):
    # Both domain and range alphabets can change when the terminals are grouped.
    source = record["certificate"]
    coords, labels = [], []
    for p in record.get("partitions", LEGACY):
        raw = [p[t] for t in grouping]
        new = normalize(raw)
        coords.append(PARTITIONS.index(new))
        labels.append(dict(zip(raw, new)))
    left = [coords[i] for i in source["L"]]
    points = domain(left)
    values = {tuple(labels[i][x] for i, x in zip(source["L"], xs)): ys
              for xs, ys in zip(source["inputs"], source["outputs"], strict=True)}
    maps = [{"rho": coords[i], "weight": [-record["normal"][i], 1],
             "assignment": [labels[i][values[tuple(p)][k]] for p in points]}
            for k, i in enumerate(source["R"])]
    return {"left": left, "domain": points, "maps": maps}


def seed_bank(base, metadata, four, small, facets):
    seen = set()
    for raw, meta in zip(base, metadata, strict=True):
        h = FROM_LEGACY(raw)
        if h in seen:
            continue
        seen.update(f(h) for f in APPLY)
        cert = (lifted(four[meta["family"]], meta["grouping"])
                if meta["kind"] == "HMEC4_lift" else elementary(h))
        verify_map(h, cert, balanced=False)
        yield {"normal": list(h), "kind": meta["kind"], "certificate": cert}
    require(len(seen) == len(base) == 1546, "elementary bank coverage")
    for record in small:
        h = list(FROM_LEGACY(record["normal"]))
        cert = lifted(record, range(5))
        verify_map(h, cert, balanced=False)
        yield {"normal": h, "kind": "small_2x2", "certificate": cert}
    for f in facets:
        yield {"kind": "facet", "facet_id": f["id"], "map_record": f["map_record"], "normal": f["normal"]}


def select(seeds, targets, more=()):
    compiler = shutil.which("clang++") or shutil.which("g++")
    require(compiler, "C++17 compiler required")
    bank = {}
    for i, seed in enumerate(seeds):
        for k, apply in enumerate(APPLY):
            bank.setdefault(apply(seed["normal"]), 120 * i + k)
    codes = list(bank.values())
    print(f"Selecting from {len(codes)} HMEIs for {len(targets)} orbits", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "select"
        subprocess.run([compiler, "-O3", "-std=c++17", ROOT / "scripts/select_bases.cpp", "-o", exe], check=True)
        with tempfile.TemporaryFile(mode="w+t") as stream:
            print(len(bank), len(targets), file=stream)
            for row in bank:
                print(" ".join(map(str, row)), file=stream)
            print(len(more), file=stream)
            if more:
                for p in PULLBACK:
                    print(*p, file=stream)
                for seed in more:
                    print(*seed["normal"], file=stream)
            for key, row in targets.items():
                print(key, *row["vector"], file=stream)
            stream.seek(0)
            result = subprocess.run([exe, "--rays"], stdin=stream, stdout=subprocess.PIPE, text=True, check=True)
    for key, line in zip(targets, result.stdout.splitlines(), strict=True):
        name, n, _, *indices = line.split()
        require(name == key and int(n) == len(indices), "selector binding")
        targets[key]["hmeis"] = [codes[t] if t < len(codes) else 120 * len(seeds) + t - len(codes)
                                 for t in map(int, indices)]


def bell_rank(row, seeds):
    # Additional balanced normals cannot increase the image on the ten Bell cuts.
    normals = [decode_hmei(t, seeds) for t in row["hmeis"]]
    return modular_rank([[sum(x for x, p in zip(h, PARTITIONS) if p[a] != p[b])
                          for a, b in itertools.combinations(range(5), 2)] for h in normals])


@lru_cache(None)
def assignments(bulk, q):
    # Small graphs: enumerate each assignment once per shape, independent of the replay oracle.
    ps = [i for i, p in enumerate(PARTITIONS) if max(p) + 1 == q]
    labels = np.array([PARTITIONS[i] + b for i in ps for b in itertools.product(range(q), repeat=bulk)])
    pairs = list(itertools.combinations(range(5 + bulk), 2))
    return ps, pairs, np.array([labels[:, i] != labels[:, j] for i, j in pairs], dtype=np.int64).T


def cuts(graph):
    bulk = graph["bulk_vertices"]
    if bulk > 4:
        return [exact_cut(graph, p) for p in PARTITIONS]
    weights = Counter()
    for u, v, w in graph["edges"]:
        require(0 <= u < v < 5 + bulk and type(w) is int and w > 0, "input edge")
        weights[u, v] += w
    require(sum(weights.values()) < 2**60, "edge weight bound")
    vector = np.zeros(51, dtype=np.int64)
    for q in range(2, 6):
        ps, pairs, crossings = assignments(bulk, q)
        costs = crossings @ [weights[pair] for pair in pairs]
        vector[ps] = costs.reshape(len(ps), -1).min(axis=1)
    return vector.tolist()


def tree_model(record, row):
    tree = record["graph"]
    edges = [[i, 5 + j, w] for j, pins in enumerate(tree["pins"]) for i, w in enumerate(pins) if w]
    edges.extend([5 + a, 5 + b, w] for a, b, w in tree["bulk_edges"] if w)
    model = {"edges": edges, "bulk_vertices": len(tree["pins"]), "edge_weight_denominator": 1}
    actual, perm, divisor = canonical(cuts(model))
    require(actual == row, "old tree cut mismatch: " + row["id"])
    return transform_graph(model, perm, denominator=divisor)


def without_isolates(g):
    used = sorted({i for u, v, _ in g["edges"] for i in (u, v) if i >= 5})
    if len(used) == g["bulk_vertices"]:
        return g
    labels = {old: new for new, old in enumerate(used, 5)}
    return {**g, "bulk_vertices": len(used),
            "edges": [[labels.get(u, u), labels.get(v, v), w] for u, v, w in g["edges"]]}


def save(rays, models, seeds, pool, keys, sources, star_keys):
    certified = {k: r for k, r in rays.items() if len(r["hmeis"]) == 50}
    used = sorted({t // 120 for r in certified.values() for t in r["hmeis"]})
    remap = {old: new for new, old in enumerate(used)}
    supports = Shards("ray-hmeis")
    for i in used:
        supports.add(seeds[i])
    supports.close()
    rows, graphs = Shards("rays"), Shards("ray-graphs")
    for i, (key, row) in enumerate(certified.items()):
        row["graph_record"] = i
        models[key] = without_isolates(models[key])
        row["model"] = model_kind(models[key])
        row["hmeis"] = [120 * remap[t // 120] + t % 120 for t in row["hmeis"]]
        rows.add(row)
        graphs.add({"id": key, **models[key]})
    rows.close()
    graphs.close()
    links = Shards("graph-ray-links")
    for g in pool:
        key = keys[g["id"]]
        if key not in certified:
            continue
        r = certified[key]
        costs = g["vector_numerators"]
        scale = math.gcd(*costs)
        primitive = tuple(x // scale for x in costs)
        k = next(k for k, f in enumerate(APPLY) if f(r["vector"]) == primitive)
        links.add({"id": g["id"], "ray_id": key, "ray_record": r["graph_record"],
                   "permutation": k, "scale": scale})
    links.close()
    stats = {"orbits": rows.count, "labeled": sum(r["orbit_size"] for r in certified.values()),
             "by_source": dict(Counter(r["source"] for r in certified.values())),
             "by_model": dict(Counter(r["model"] for r in certified.values())),
             "simple_tree_crosswalk": dict(Counter(r["simple_tree_set"] for r in certified.values()
                                                   if "simple_tree_set" in r)),
             "loop_crosswalk": sum("loop_id" in r for r in certified.values()),
             "star_crosswalk": len(star_keys & certified.keys()), "hmei_seeds": supports.count,
             "facet_graph_links": links.count, "complete": False}
    audit = {"source_sha256": sources, "selector_sha256": file_hash(ROOT / "scripts/select_bases.cpp"),
             "importer_sha256": file_hash(Path(__file__)), "certified": stats,
             "historical_union": 13676, "total_candidate_orbits": len(rays),
             "not_certified_not_a_nonextremality_result": len(rays) - len(certified)}
    write_json(ROOT / "audit/RAY_IMPORT.json", audit)
    path = ROOT / "data/n=5/catalogue.json"
    catalogue = read_json(path)
    for family in catalogue["family_counts"]:
        index = path.parent / family / "graph-realizations.json"
        write_json(index, {**read_json(index), "ray_links": "../graph-ray-links.json",
                           "ray_index": "../rays.json", "ray_graph_index": "../ray-graphs.json"})
    write_json(path, {**catalogue, "extreme_ray_catalogue_included": True, "extreme_rays": stats})
    print(stats, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, required=True)
    args = parser.parse_args()
    base = args.source_root / "HMEC5_F702_RAYS"
    sources = {}

    def load(path):
        require(not getattr(path.stat(), "st_flags", 0) & 0x40000000, "cloud placeholder: " + str(path))
        sources[str(path.relative_to(args.source_root))] = file_hash(path)
        if path.suffix == ".npy":
            return np.load(path, allow_pickle=False).tolist()
        return read_json(path)

    order = load(args.source_root / "HMEC5_F385_ANALYSIS/data/coordinate_order.json")
    require([tuple(r["restricted_growth_string"]) for r in order] == LEGACY, "source coordinates")
    raw = load(base / "audit/merged/HMEC5_CERTIFIED_RAY_UNION.json.gz")
    rays, models = {}, {}
    for item in raw:
        key = item["ray_id"]
        row, k, scale = canonical(FROM_LEGACY(item["vector"]))
        require(row["id"] == key and row["orbit_size"] == item["orbit_size"] and k == 0 and scale == 1
                and key not in rays, "legacy ray binding: " + key)
        graph = item["graph"]
        actual, perm, divisor = canonical(cuts(graph))
        require(graph["edge_weight_denominator"] == 1 and actual == row, "legacy cut mismatch: " + key)
        models[key] = transform_graph(graph, perm, denominator=divisor)
        rays[key] = {**row, "source": item["membership"]}
        old = item.get("F385_record", {})
        if old.get("old_id"):
            rays[key]["f385_id"] = old["old_id"]
        if "T53" in old.get("sources", []):
            rays[key]["simple_tree_set"] = "T52" if "T52" in old["sources"] else "T53_only"
        if "bulk_edges" in old.get("graph", {}) and graph["bulk_vertices"] > 1:
            tree = tree_model(old, row)
            if ("simple_tree_set" in rays[key] or
                    (tree["bulk_vertices"], len(tree["edges"])) < (graph["bulk_vertices"], len(graph["edges"]))):
                models[key] = tree
    require(Counter(r["source"] for r in rays.values()) ==
            {"both": 5473, "F702_only": 7415, "F385_only": 788}, "historical census")
    historical = set(rays)
    del raw
    loop = load(args.source_root / "HMEC5_TREE_LOOP_EXPANSION/data/extreme_rays.json")
    require(loop["coordinate_order"] == list(map(list, PARTITIONS)), "loop coordinates")
    for item in loop["rays"]:
        key = canonical(item["primitive_vector"])[0]["id"]
        require(key in historical and "loop_id" not in rays[key], "loop coverage")
        rays[key]["loop_id"] = item["id"]
    stars = load(args.source_root / "star_multientropy_codex/n5/extreme_ray_orbits.json")
    star_keys = set()
    for star in stars["orbits"]:
        g = {"bulk_vertices": 1, "edge_weight_denominator": 1,
             "edges": [[i, 5, w] for i, w in enumerate(star["weights"]) if w]}
        row, k, d = canonical(cuts(g))
        key = row["id"]
        star_keys.add(key)
        if key in rays:
            rays[key]["star"] = True
            if models[key]["bulk_vertices"] > 0:
                models[key] = transform_graph(g, k, denominator=d)
        if key not in rays:
            rays[key] = {**row, "source": "star_pool", "star": True}
            models[key] = transform_graph(g, k, denominator=d)
    pool = list(iter_records(ROOT, "graphs"))
    keys = {}
    for g in pool:
        row, k, d = canonical(g["vector_numerators"])
        key = row["id"]
        keys[g["id"]] = key
        if key not in rays:
            rays[key] = {**row, "source": "facet_pool"}
            models[key] = transform_graph(g, k, denominator=d)
        require(rays[key]["vector"] == row["vector"], "ray hash collision")
    print("Historical, loops, stars, pool directions, combined:", len(historical), len(loop["rays"]),
          len(star_keys), len(set(keys.values())), len(rays), flush=True)
    facets = list(iter_records(ROOT, "facets"))
    primary = [f for f in facets if f["family"] in ("single_Q_702", "type32")]
    seeds = list(seed_bank(load(base / "data/Hbase.npy"), load(base / "data/base_metadata.json"),
                           load(base / "input702/certificates/HMEC4_source_maps.json"),
                           load(base / "input702/certificates/small_2x2_maps.json"), primary))
    select(seeds, rays)
    missing = [key for key in historical if len(rays[key]["hmeis"]) != 50]
    print("Incomplete historical:", len(missing), sorted(missing)[:10], "pool ranks:",
          Counter(len(r["hmeis"]) for key, r in rays.items() if key not in historical), flush=True)
    require(not missing, "historical ray missing a dual basis")
    pending = {k: r for k, r in rays.items() if len(r["hmeis"]) < 50 and bell_rank(r, seeds) == 10}
    if pending:
        more = [{"kind": "facet", "facet_id": f["id"], "map_record": f["map_record"], "normal": f["normal"]}
                for f in facets if f["family"] not in ("single_Q_702", "type32")]
        more.sort(key=lambda s: sum(map(abs, s["normal"])))
        print("Extended pass:", len(pending), "targets and", len(more), "more seeds", flush=True)
        select(seeds, pending, more)
        seeds.extend(more)
    save(rays, models, seeds, pool, keys, sources, star_keys)


if __name__ == "__main__":
    main()

"""Build the v0.3 delta in a separate directory from v0.2 and the two submissions."""
import argparse
from collections import Counter, defaultdict
import csv
import json
import lzma
from pathlib import Path
import shutil

import numpy as np
from import_recovery import Shards
from hmec.core import digest, file_hash, iter_records, read_json, require, write_json
from hmec.rays import APPLY, PULLBACK, transform_graph
from hmec.witnesses import WitnessIndex, ENCODING

T = "type1112"
PRIME = 1000003


def choose(rows, limit=50):
    """Greedy linear independence, in priority order. Return original row indices."""
    a = np.array(rows, dtype=np.int64) % PRIME
    selected = []
    for i, row in enumerate(a):
        pivots = np.flatnonzero(row)
        if not len(pivots):
            continue
        selected.append(i)
        if len(selected) == limit:
            break
        j = pivots[0]
        u = row * pow(int(row[j]), -1, PRIME) % PRIME
        rest = a[i+1:]
        rest[:] = (rest - rest[:, j, None] * u) % PRIME
    return selected


def new_bases(facets, rays, shared):
    h = np.array([f["normal"] for f in facets], dtype=np.int64)
    v = np.array([r["vector"] for r in rays], dtype=np.int64)
    # Integer dot products in float32 are exact under this absolute sum bound.
    require(v.min() >= 0 and np.abs(h).sum(1).max() * v.max() < 2**24, "dot bound")
    labels = np.array(PULLBACK)
    selected = [[] for f in facets]
    rows = [[] for f in facets]
    outside = [None] * len(facets)
    # First try instances already in the old table, then scan every orbit.
    for start in range(-192, len(rays), 192):
        ids = np.asarray(sorted(shared)) if start < 0 else np.arange(120*start, 120*min(start+192, len(rays)))
        image = v[(ids//120)[:, None], labels[ids % 120]]
        todo = [i for i, b in enumerate(selected) if len(b) < 50]
        dots = h[todo].astype('f') @ image.astype('f').T
        require(dots.min() >= 0, "negative ray slack")
        for i, row in zip(todo, dots):
            if outside[i] is None:
                outside[i] = int(ids[np.flatnonzero(row)[0]])
            tight = np.flatnonzero(row == 0)
            if not len(tight):
                continue
            # Eliminate modulo the current orthogonal complement in one batch.
            a = np.array(rows[i] + image[tight].tolist(), dtype=np.int64)
            pool = selected[i] + ids[tight].tolist()
            ix = choose(a)
            selected[i] = [pool[j] for j in ix]
            rows[i] = a[ix].tolist()
    require(Counter(map(len, selected)) == {50:373, 49:9}, "new rank distribution")
    return list(zip(selected, outside))


def append_shard(base, dest, key, first, rows):
    old = read_json(base / T / (key + ".json"))
    writer = Shards(key, dest / T, first)
    writer.index = old["shards"]
    for row in rows:
        writer.add(row)
    writer.flush()
    old["records"] += len(rows)
    write_json(dest / T / (key + ".json"), old)


def build(previous, eleven, combined, stage):
    base = previous / "data/n=5"
    dest = stage / "data/n=5"
    require(not stage.exists(), "use a fresh staging path")
    dest.mkdir(parents=True)
    old = read_json(base / "catalogue.json")
    require(old["total_source_accepted_orbits"] == 73286 and old["extreme_rays"]["orbits"] == 13709, "v0.2 input")
    payload = combined / "data/n=5"
    for key in ("rays", "ray-hmeis", "ray-graphs"):
        index = read_json(payload / (key+".json"))
        prefix = read_json(base / (key+".json"))["shards"]
        require(index["shards"][:len(prefix)] == prefix, "ray prefix: "+key)
        for s in index["shards"][len(prefix):]:
            path = payload / s["path"]
            require(file_hash(path) == s["sha256"], "submitted shard")
            (dest / s["path"]).parent.mkdir(exist_ok=True)
            shutil.copyfile(path, dest / s["path"])
        write_json(dest / (key+".json"), index)
    # Load the appended rows without copying the base release into staging.
    def merged(key):
        import gzip
        result = list(iter_records(previous, key))
        n = len(result)
        for s in read_json(dest / (key+".json"))["shards"]:
            if s["first_record"] >= n:
                with gzip.open(dest / s["path"]) as stream:
                    result.extend(map(json.loads, stream))
        return result

    rays = merged("rays")
    models = merged("ray-graphs")
    require(len(rays) == len(models) == 27892, "ray count")
    def submitted(key):
        with (eleven / "new-facets" / (key + ".jsonl")).open() as stream:
            return list(map(json.loads, stream))

    new = submitted("facets")
    maps = submitted("maps")
    extras = submitted("ranks")
    require(len(new) == 382, "new count")
    for i, (f, m, r) in enumerate(zip(new, maps, extras, strict=True), 73286):
        require(f["id"] == m["id"] == r["id"] and sum(x<0 for x in f["normal"]) == 11, "new binding")
        for field in ("formula", "orbit_key", "negative", "positive", "comparison", "bell_balanced",
                      "non_lift", "terminals"):
            f.pop(field)
        f.update(number=i, map_record=i, rank_record=i)
    append_shard(base, dest, "facets", 73286, new)
    append_shard(base, dest, "maps", 73286, maps)
    tex = (base / T / "expressions.tex").read_text().rstrip() + "\n"
    (dest / T / "expressions.tex").write_text(tex + "".join(
        f["latex"] + " % " + f["id"] + " " + f["evidence_status"] + "\n" for f in new))

    table = combined / "facet-table.csv.xz"
    shared = set()
    with lzma.open(table, "rt") as stream:
        for row in csv.DictReader(stream):
            shared.update(map(int, row["rays"].split()))
            shared.add(int(row["outside_ray"]))
    print("Selecting witnesses for the 382 additions", flush=True)
    added = new_bases(new, rays, shared)
    shared.update(t for ids, outside in added for t in [*ids, outside])
    links = Shards("graph-ray-links", dest)
    graphs = Shards("graphs", dest)
    vectors, refs, fallback = [], {}, {}
    for t in sorted(shared):
        i, k = divmod(t, 120)
        ray, graph = rays[i], models[i]
        d = graph["edge_weight_denominator"]
        model = transform_graph(graph, k, d)
        vector = [x*d for x in APPLY[k](ray["vector"])]
        sha = digest(model)
        key = "G-" + sha[:24]
        refs[t] = len(vectors)
        vectors.append(vector)
        links.add(dict(id=key, ray_record=i, ray_id=ray["id"], permutation=k, scale=d))
        graphs.add(dict(model, id=key, model_sha256=sha, vector_numerators=vector, vector_denominator=1))
    links.close()
    index = WitnessIndex(previous)
    by_id = {g["id"]:g for g in index.graphs + submitted("graphs")}
    writers = {family: Shards("rank-certificates", dest / family,
                 read_json(base / family / "summary.json")["first_global_record"]) for family in old["family_counts"]}
    used = defaultdict(set)
    counts = Counter()
    def emit(f, ids, outside, original):
        family = f["family"]
        basis = [refs[t] for t in ids]
        counts[len(basis)] += 1
        if len(basis) < 50:
            original = sorted(original, key=lambda g:g["id"] not in fallback)
            chosen = choose([vectors[j] for j in basis] + [g["vector_numerators"] for g in original])
            n = len(basis)
            require(len(chosen) == 50 and chosen[:n] == list(range(n)), "basis completion: " + f["id"])
            for j in chosen[n:]:
                g = original[j-n]
                if g["id"] not in fallback:
                    graphs.add(g)
                    fallback[g["id"]] = -len(vectors)-len(fallback)-1
                basis.append(fallback[g["id"]])
        used[family].update([*basis, refs[outside]])
        writers[family].add(dict(id=f["id"], saturated_refs=basis, outside_ref=refs[outside],
                                required_rank=50, rank_prime=PRIME))

    with lzma.open(table, "rt") as stream:
        for f, r, row in zip(iter_records(previous, "facets"), iter_records(previous, "rank-certificates"),
                             csv.DictReader(stream), strict=True):
            require(f["id"] == r["id"] == row["facet_id"], "submitted row")
            if f["number"] == 54508:
                writers[T].flush()
                writers[T].count = 61343
            ids = list(map(int, row["rays"].split()))
            require(len(ids) == int(row["rank"]), "submitted ray count")
            emit(f, ids, int(row["outside_ray"]), [index.graph(j) for j in r["saturated_refs"]] if len(ids)<50 else [])
    for f, r, (ids, outside) in zip(new, extras, added, strict=True):
        emit(f, ids, outside, [by_id[j] for j in r["saturated_graph_ids"]])
    require(counts == {50:72521, 49:1090, 48:50, 47:7}, "rank distribution")
    graphs.close()
    old["family_counts"][T] = old["portable_rank50_certificates"][T] = 16469
    for family, writer in writers.items():
        writer.close()
        path = dest / family / "rank-certificates.json"
        local = read_json(path)
        local.update(reference_encoding=ENCODING, records=old["family_counts"][family])
        write_json(path, local)
        scope = read_json(base / family / "graph-realizations.json")
        scope.update(ray_instances=sorted(i for i in used[family] if i>=0),
                     fallback_graphs=sorted(-1-i for i in used[family] if i<0))
        write_json(dest / family / "graph-realizations.json", scope)
    for key in ("facets", "maps", "rank-certificates"):
        filename = key + ".json"
        merged_index = read_json(base / filename)
        shards = []
        for family in writers:
            p = (dest if family==T or key=="rank-certificates" else base) / family / filename
            shards.extend(dict(s, path=family+"/"+s["path"]) for s in read_json(p)["shards"])
        merged_index.update(records=73668, shards=sorted(shards,key=lambda s:s["first_record"]))
        write_json(dest / filename, merged_index)
    scope = dict(max_distinct_rhs_terms=11, orbits=1922, by_rhs={"7":1,"8":8,"9":52,"10":310,"11":1551},
                 proof="type1112/through-11/PROOF.md")
    summary = read_json(base / T / "summary.json")
    summary.update(source_accepted_orbits=16469, portable_rank50_certificates=16469,
                   complete_subclass=scope, global_ranges_inclusive=[[50364,54507],[61343,73667]])
    write_json(dest / T / "summary.json", summary)
    stats = read_json(payload / "catalogue.json")["extreme_rays"]
    stats["facet_graph_links"] = len(vectors)
    old.update(total_source_accepted_orbits=73668, unique_graphs=graphs.count, extreme_rays=stats,
               type1112_complete_subclass=scope, saturated_ray_counts={str(k):counts[k] for k in sorted(counts)})
    write_json(dest / "catalogue.json", old)
    receipt = dict(baseline="v0.2.0", added_facets=382, added_rays=14183, table_sha256=file_hash(table),
                   first_new_facet=73286, first_new_ray=13709, distinct_fallback_graphs=len(fallback),
                   saturated_ray_counts=old["saturated_ray_counts"], ray_instances=len(vectors),
                   importer_sha256=file_hash(Path(__file__)), inputs={
                       p.name:file_hash(p) for p in sorted((eleven/"new-facets").glob("*.jsonl"))})
    (stage / "audit").mkdir()
    write_json(stage / "audit/V03_IMPORT.json", receipt)
    print(receipt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("previous", "eleven", "combined", "stage"):
        parser.add_argument(arg, type=Path)
    build(**vars(parser.parse_args()))

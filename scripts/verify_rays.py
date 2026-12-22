"""Certificate replay for the graph-cone extreme rays. Called by verify_database."""
from collections import Counter, defaultdict
import gzip
import subprocess
import tempfile

from hmec.core import PARTITIONS, ROOT, exact_cut, file_hash, iter_records, read_json, require, verify_map
from hmec.rays import canonical, decode_hmei, linked_vector, model_kind, relabel_map, transform_graph
from hmec.witnesses import ENCODING


def validity_bank(facets, codes):
    seeds = list(iter_records(ROOT, "ray-hmeis"))
    wanted = {s["map_record"] for s in seeds if s["kind"] == "facet"}
    maps = {i: m for i, m in enumerate(iter_records(ROOT, "maps")) if i in wanted}
    pairs, proofs = 0, []
    for s in seeds:
        if s["kind"] == "facet":
            n = s["map_record"]
            require(type(n) is int and 0 <= n < len(facets), "support map index")
            f, cert = facets[n], maps[n]
            require(f["id"] == s["facet_id"] == cert["id"] and f["normal"] == s["normal"]
                    and f["map_record"] == n, "facet HMEI seed binding")
            pairs += verify_map(s["normal"], cert)
        else:
            cert = s["certificate"]
            pairs += verify_map(s["normal"], cert, balanced=False)
        proofs.append(cert)
    expanded_pairs = 0
    for t in codes:
        h = decode_hmei(t, seeds)
        i, k = divmod(t, 120)
        expanded_pairs += verify_map(h, relabel_map(proofs[i], k), balanced=seeds[i]["kind"] == "facet")
    return seeds, pairs, expanded_pairs


def verify_minors(rays, seeds, codes, executable):
    lookup = {t: i for i, t in enumerate(codes)}
    with tempfile.TemporaryFile(mode="w+t") as stream:
        print(len(codes), len(rays), file=stream)
        for t in codes:
            print(*decode_hmei(t, seeds), file=stream)
        require({t // 120 for t in codes} == set(range(len(seeds))), "unreferenced HMEI seed")
        for r in rays:
            ids = r["hmeis"]
            require(len(ids) == len(set(ids)) == 50 and all(type(t) is int for t in ids), "HMEI count")
            print(r["id"], *r["vector"], *(lookup[t] for t in ids), file=stream)
        stream.seek(0)
        result = subprocess.run([executable, "--rays"], stdin=stream, stdout=subprocess.PIPE, check=True)
    # The row number, rather than a second copy of each ID, binds this compact receipt.
    residues = bytearray()
    for row, line in zip(rays, result.stdout.decode().splitlines(), strict=True):
        key, col, det = line.split(",")
        require(key == row["id"] and int(col) == next(i for i, x in enumerate(row["vector"]) if x)
                and 0 < int(det) < 1000003, "ray determinant receipt")
        residues.extend(f"{col},{det}\n".encode())
    path = ROOT / "audit/ray_minors.csv.gz"
    path.write_bytes(gzip.compress(bytes(residues), compresslevel=9, mtime=0))
    return file_hash(path)


def check_cuts(g, vector):
    b, d = g["bulk_vertices"], g["edge_weight_denominator"]
    require(type(b) is int and b >= 0 and type(d) is int and d > 0, "ray graph size/scale")
    for u, v, w in g["edges"]:
        require(all(type(x) is int for x in (u, v, w)) and 0 <= u < v < 5+b and w > 0, "ray edge")
    require({i for u, v, _ in g["edges"] for i in (u, v) if i >= 5} == set(range(5, 5+b)), "isolated bulk")
    for j, p in enumerate(PARTITIONS):
        require(exact_cut(g, p) == d * vector[j], f"ray cut mismatch: {g.get('id')}, coordinate {j}")


def check_links(rays, graphs, witnesses, facets):
    links = {}
    for link in witnesses.links:
        i = link["ray_record"]
        require(type(i) is int and 0 <= i < len(rays) and link["id"] not in links, "link row")
        vector = linked_vector(rays[i], link)
        model = transform_graph(graphs[i], link["permutation"], link["scale"])
        check_cuts({**model, "id": link["id"]}, vector)
        links[link["id"]] = vector
    ids = {r["id"] for r in rays}
    require(set(links) == {g["id"] for g in witnesses.graphs if canonical(g["vector_numerators"])[0]["id"] in ids},
            "missing or spurious ray link")
    for g in witnesses.graphs:
        if g["id"] in links:
            require(g["vector_numerators"] == links[g["id"]], "linked vector equality")
    usage, family_graphs = defaultdict(Counter), defaultdict(set)
    for f, rank in zip(facets, iter_records(ROOT, "rank-certificates"), strict=True):
        require(f["id"] == rank["id"], "facet rank binding")
        counts = usage[f["family"]]
        refs = rank["saturated_refs"]
        for ref in [*refs, rank["outside_ref"]]:
            witnesses.graph(ref)
            family_graphs[f["family"]].add(ref)
        n = sum(ref >= 0 for ref in refs)
        counts.update({"saturated_rows": len(refs), "ray_rows": n,
                       "with_ray": int(n > 0), "all_50_from_rays": int(n == 50),
                       "outside_from_ray": int(rank["outside_ref"] >= 0)})
    for family, ids in family_graphs.items():
        index = read_json(ROOT / "data/n=5" / family / "graph-realizations.json")
        require(index["ray_links"] == "../graph-ray-links.json" and index["ray_index"] == "../rays.json"
                and index["ray_graph_index"] == "../ray-graphs.json" and index["reference_encoding"] == ENCODING
                and index["shared_graph_index"] == "../graphs.json" and index["rank_bindings"] == "rank-certificates.json"
                and index["ray_instances"] == sorted(i for i in ids if i >= 0)
                and index["fallback_graphs"] == sorted(-1-i for i in ids if i < 0),
                "family graph index: " + family)
    require(set.union(*family_graphs.values()) == set(witnesses.by_id.values()), "witness pool usage")
    return len(links), dict(usage)


def verify_rays(facets, witnesses, catalogue, executable):
    rays = list(iter_records(ROOT, "rays"))
    graphs = list(iter_records(ROOT, "ray-graphs"))
    codes = sorted({t for r in rays for t in r["hmeis"]})
    seeds, pairs, expanded_pairs = validity_bank(facets, codes)
    distinct, loop_ids = set(), set()
    for i, (r, g) in enumerate(zip(rays, graphs, strict=True)):
        key = r["id"]
        require(type(r["graph_record"]) is int and i == r["graph_record"] and g["id"] == key
                and key not in distinct, "ray graph order or duplicate")
        distinct.add(key)
        row, k, d = canonical(r["vector"])
        require(k == 0 and d == 1 and row["id"] == key and row["orbit_size"] == r["orbit_size"],
                "ray orbit or content ID: " + key)
        if "loop_id" in r:
            require(r["loop_id"] not in loop_ids, "duplicate loop alias")
            loop_ids.add(r["loop_id"])
        check_cuts(g, r["vector"])
        require(model_kind(g) == r["model"], "model kind: " + key)
        if "simple_tree_set" in r:
            require(r["model"] in ("simple_tree", "bell"), "simple-tree witness: " + key)
        if (i+1) % 2000 == 0:
            print(f"Ray graph cuts: {i+1}/{len(rays)}", flush=True)
    minors = verify_minors(rays, seeds, codes, executable)
    nlinks, usage = check_links(rays, graphs, witnesses, facets)
    sources = Counter(r["source"] for r in rays)
    require((sources["both"], sources["F385_only"], sources["F702_only"]) == (5473, 788, 7415),
            "historical ray coverage")
    require(len(loop_ids) == 101 and sum(r["orbit_size"] for r in rays if "loop_id" in r) == 10572,
            "loop crosswalk census")
    simple = Counter(r["simple_tree_set"] for r in rays if "simple_tree_set" in r)
    require(simple == {"T52": 230, "T53_only": 88}, "simple tree coverage")
    stats = {"orbits": len(rays), "labeled": sum(r["orbit_size"] for r in rays),
             "by_model": dict(Counter(r["model"] for r in rays)), "simple_tree_crosswalk": dict(simple),
             "by_source": dict(sources), "loop_crosswalk": len(loop_ids),
             "star_crosswalk": sum(r.get("star", False) for r in rays), "hmei_seeds": len(seeds),
             "facet_graph_links": nlinks, "complete": False}
    require(catalogue["extreme_ray_catalogue_included"] is True and stats == catalogue["extreme_rays"],
            "ray census")
    return {**stats, "passed": len(rays), "exact_coordinates": len(rays)*51,
            "linked_orbits": len({link["ray_id"] for link in witnesses.links}),
            "linked_graph_coordinates": nlinks*51, "facet_usage": usage, "seed_pair_checks": pairs,
            "seed_kinds": dict(Counter(s["kind"] for s in seeds)), "distinct_support_codes": len(codes),
            "expanded_map_pair_checks": expanded_pairs,
            "integer_saturations": len(rays)*50, "rank": 50, "prime": 1000003, "minors_sha256": minors,
            "code_sha256": {f: file_hash(ROOT / f) for f in ("src/hmec/rays.py", "scripts/verify_rays.py",
                                                               "scripts/rank_check.cpp")}}

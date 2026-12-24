#!/usr/bin/env python3
"""Replay all certificates and bounded type1112 completeness through eleven terms."""
import argparse
import collections
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from hmec.core import (PARTITIONS, brute_cut, digest, exact_cut, expression, file_hash,
                       iter_records, modular_rank, read_json, require, verify_map, write_json)
from verify_rays import verify_rays
from verify_through10 import verify_through10
from hmec.rays import APPLY
from hmec.witnesses import ENCODING, WitnessIndex

# Nonzero responses in AB, AC, AD, AE, BC, BD, BE, CD, CE, DE order.
NONZERO_BELL = {
    "HMEC5-others-72d7315a533068979b653742": (0,1,1,0,0,0,0,0,0,0),
    "HMEC5-others-9726d7576306fb6b35269844": (1,0,0,0,0,0,0,0,0,0),
    "HMEC5-others-0f4e2c763fd4a7723886cdec": (0,0,0,0,2,0,0,0,0,0),
    "HMEC5-others-7befd540dfb71515f2a5f81b": (0,0,0,0,2,0,0,0,0,0),
    "HMEC5-others-a5c85f56e398e88c6041e18b": (0,0,2,0,0,0,0,0,0,0),
}


def verify_facet_map(facet, certificate, bells):
    expected = NONZERO_BELL.get(facet["id"])
    require(facet.get("bell_balanced", True) is (expected is None), "Bell flag mismatch")
    if expected is not None:
        response = tuple(sum(a*b for a,b in zip(facet["normal"], row)) for row in bells)
        require(response == expected, "Bell response mismatch")
    return verify_map(facet["normal"], certificate, balanced=expected is None)


def verify_family_files(catalogue):
    base = ROOT / "data/n=5"
    hashes = {}
    for family, n in catalogue["family_counts"].items():
        for filename in ("facets.json", "maps.json", "rank-certificates.json", "summary.json",
                         "expressions.tex", "graph-realizations.json"):
            path = base / family / filename
            hashes[str(path.relative_to(ROOT))] = file_hash(path)
        summary = read_json(base / family / "summary.json")
        require(summary["source_accepted_orbits"] == summary["portable_rank50_certificates"] == n and
                summary["historical_theorems_not_replayed"] == 0, "family summary")
        if family == "type1112":
            require(not summary["completeness_claimed"] and
                    summary["complete_subclass"] == catalogue["type1112_complete_subclass"], "bounded scope")
        for name in ("facets", "maps", "rank-certificates"):
            local = read_json(base / family / (name + ".json"))
            global_index = read_json(base / (name + ".json"))
            if name == "rank-certificates":
                require(local["reference_encoding"] == global_index["reference_encoding"] == ENCODING, "encoding")
            entries = [{**s, "path":family + "/" + s["path"]} for s in local["shards"]]
            require(local["records"] == n == sum(s["records"] for s in entries) and
                    entries == [s for s in global_index["shards"] if s["path"].startswith(family + "/")],
                    "family/global mismatch " + family + "/" + name)
        with (base / family / "expressions.tex").open() as stream:
            exprs = (line.strip() for line in stream if not line.startswith("%"))
            for line, f in zip(exprs, iter_records(ROOT, family + "/facets"), strict=True):
                require(line == f["latex"] + " % " + f["id"] + " " + f["evidence_status"], "TeX expression")
    return hashes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=("maps", "graphs", "ranks", "rays", "through10", "through11", "all"), default="all")
    args = parser.parse_args()
    through11 = args.stage in ("through11", "all")
    through10 = through11 or args.stage == "through10"
    start = time.monotonic()
    audit = ROOT / "audit"
    audit.mkdir(exist_ok=True)
    report = {"stage": args.stage, "status": "RUNNING", "python": platform.python_version(),
              "full_completeness_search_replayed": False}
    try:
        coordinates = read_json(ROOT / "data/n=5/coordinates.json")
        require(coordinates["partitions"] == [list(p) for p in PARTITIONS], "coordinate order")
        bells = [[int(p[a] != p[b]) for p in PARTITIONS] for a, b in itertools.combinations(range(5), 2)]
        require(modular_rank(bells) == 10, "Bell rank 10")
        indices = {}
        for collection in ("facets", "maps", "graphs", "rank-certificates", "type1112/historical-certificates",
                           "rays", "ray-graphs", "ray-hmeis", "graph-ray-links"):
            index_path = ROOT / "data/n=5" / (collection + ".json")
            indices[collection] = file_hash(index_path)
            index = read_json(index_path)
            total = 0
            for shard in index["shards"]:
                path = index_path.parent / shard["path"]
                require(path.stat().st_size == shard["bytes"] and file_hash(path) == shard["sha256"], "shard integrity")
                require(shard["first_record"] == total, "contiguous shard offsets")
                with gzip.open(path, "rb") as stream:
                    payload = stream.read()
                require(hashlib.sha256(payload).hexdigest() == shard["uncompressed_sha256"], "decompressed shard integrity")
                require(len(payload.splitlines()) == shard["records"], "actual shard row count")
                total += shard["records"]
            require(total == index["records"], "shard count sum")
        report["input_index_sha256"] = indices
        catalogue = read_json(ROOT / "data/n=5/catalogue.json")
        require(catalogue["rank_reference_encoding"] == ENCODING, "rank format")
        report["family_sha256"] = verify_family_files(catalogue)
        report["catalogue_sha256"] = file_hash(ROOT / "data/n=5/catalogue.json")
        facets = list(iter_records(ROOT, "facets"))
        require(len(facets) == catalogue["total_source_accepted_orbits"] and len({f["id"] for f in facets}) == len(facets), "facet census")
        counts = collections.Counter(f["family"] for f in facets)
        require(counts == catalogue["family_counts"], "family census")
        require(all(counts[k] == n for k, n in {"single_Q_702": 702, "type32": 23, "type221": 49639}.items()), "original complete families")
        portable = [f for f in facets if f["evidence_status"] == "PORTABLE_RANK50_CERTIFICATE"]
        historical_count = len(facets) - len(portable)
        require(collections.Counter(f["family"] for f in portable) ==
                {k: v for k, v in catalogue["portable_rank50_certificates"].items() if v}, "portable census")
        require(historical_count == sum(catalogue["historical_theorems_not_replayed"].values()) == 0,
                "partial certificates are not accepted in v2")
        require(counts["type1112"] == 67708 and counts["others"] == 8477 and
                sum(f["S5_orbit_size"] for f in facets) == 14900831, "additional families")
        require({f["id"] for f in facets if not f.get("bell_balanced", True)} == NONZERO_BELL.keys()
                and catalogue["bell_balanced_orbits"] == len(facets)-len(NONZERO_BELL), "Bell census")
        report["facethood_scope"] = {"source_accepted_records": len(facets), "portable_rank50_certificates": len(portable),
            "historical_theorems_not_replayed": historical_count, "all_catalogued_facethood_replayed": False}
        seen = set()
        for n, f in enumerate(facets):
            require(f["number"] == n and f["map_record"] == n and f["rank_record"] == n, "record binding")
            require(digest(f["normal"]) == f["normal_sha256"] and expression(f["normal"]) == f["latex"], "normal/formula binding")
            require(f["id"] == "HMEC5-" + f["family"] + "-" + digest(f["normal"])[:24], "facet content ID")
            support = {i for i, x in enumerate(f["normal"]) if x > 0}
            if f["family"] in ("single_Q_702", "type32", "type221"):
                expected_support = {"single_Q_702": {50}, "type32": {50, 2}, "type221": {50, 9}}[f["family"]]
                require(support == expected_support, "family sign pattern")
            else:
                strict1112 = len(support) == 2 and 50 in support and max(PARTITIONS[next(iter(support - {50}))]) == 3
                require((f["family"] == "type1112" and strict1112) or (f["family"] == "others" and not strict1112), "additional family sign pattern")
                if f["family"] == "others":
                    require(support != {50}, "single-Q record misfiled as others")
                    if len(support) == 2 and 50 in support:
                        p = PARTITIONS[next(iter(support - {50}))]
                        sizes = sorted(p.count(k) for k in set(p))
                        require(sizes not in ([2, 3], [1, 2, 2], [1, 1, 1, 2]), "known sign family misfiled as others")
            orbit = {op(f["normal"]) for op in APPLY}
            key = min(orbit)
            require(key not in seen and f["S5_orbit_size"] == len(orbit) and
                    len(orbit) * f["S5_stabilizer_order"] == 120, "repeated orbit or orbit size: " + f["id"])
            seen.add(key)
        del seen
        constraints = {}
        for family, filename, sigma, number in (("type32", "type32_five.json", 2, 5),
                                                ("type221", "type221_ninety_one.json", 9, 91)):
            path = ROOT / "data/n=5/constraints" / filename
            rows = read_json(path)["constraints"]
            require(len(rows) == number and all(len(r["coefficients"]) == 51 for r in rows), "coefficient constraints")
            constraints[family] = {"rows": rows, "sigma": sigma, "sha256": file_hash(path)}
        for f in facets:
            if f["family"] not in constraints:
                continue
            model = constraints[f["family"]]
            h, sigma = f["normal"], model["sigma"]
            coeff = [h[50], h[sigma]] + [-h[j] for j in range(51) if j not in (50, sigma)]
            require(all(sum(a * b for a, b in zip(r["coefficients"], coeff)) >= 0 for r in model["rows"]),
                    "coefficient constraint violation: " + f["id"])
        report["coefficient_constraints"] = {k: {"rows": len(v["rows"]), "sha256": v["sha256"]}
                                             for k, v in constraints.items()}
        historical_base = ROOT / "data/n=5/type1112"
        historical_index = read_json(historical_base / "historical-certificates.json")
        history = [json.loads(line) for shard in historical_index["shards"]
                   for line in gzip.open(historical_base / shard["path"], "rt")]
        receipt = ROOT / "audit/TYPE1112_IMPORT.json"
        report["type1112_import_sha256"] = file_hash(receipt)
        repairs = read_json(receipt)["repairs"]
        require(len(history) == len(repairs) == 275 and {h["id"] for h in history} == set(repairs),
                "archival records for repaired facets")
        migration = audit / "V03_IMPORT.json"
        report["v03_import_sha256"] = file_hash(migration)
        delta = read_json(migration)
        require(delta["saturated_ray_counts"] ==
                {"47":7, "48":50, "49":1090, "50":72521} and delta["added_facets"] == 382 and
                delta["added_rays"] == 14183 and
                delta["importer_sha256"] == file_hash(ROOT / "scripts/integrate_v03.py"), "v0.3 delta")
        current = audit / "V04_IMPORT.json"
        report["v04_import_sha256"] = file_hash(current)
        delta = read_json(current)
        require(delta["baseline"] == "v0.3.0" and delta["added_facets"] == 52881 and
                delta["new_discoveries"] == 52874 and delta["old_bases_completed"] == 1147 and
                delta["first_new_facet"] == 73668 and delta["first_new_ray"] == 27892 and
                delta["added_rays"] == 579 and catalogue["extreme_rays"]["orbits"] == 28471 and
                delta["crosswalk_facets"] == [f["id"] for f in facets[-7:]] and
                set(delta["non_bell_balanced"]) == NONZERO_BELL.keys() and
                delta["saturated_ray_counts"] == catalogue["saturated_ray_counts"] and
                delta["importer_sha256"] == file_hash(ROOT / "scripts/integrate_v04.py"), "v0.4 delta")
        if through10 or args.stage == "maps":
            pairs, checked = 0, 0
            for facet, certificate in itertools.zip_longest(facets, iter_records(ROOT, "maps")):
                require(facet is not None and certificate is not None and facet["id"] == certificate["id"], "map binding/count")
                pairs += verify_facet_map(facet, certificate, bells)
                checked += 1
                if checked % 10000 == 0:
                    print(f"Maps: {checked}; all product-space pairs checked", flush=True)
            report["maps"] = {"passed": checked, "pair_checks": pairs,
                              "bell_balanced": checked-len(NONZERO_BELL),
                              "nonzero_bell_responses": NONZERO_BELL}
        if through10 or args.stage in ("graphs", "ranks", "rays"):
            witnesses = WitnessIndex(ROOT)
            graph_list = witnesses.graphs
            require(len(graph_list) == catalogue["unique_graphs"] and len(witnesses.links) == delta["ray_instances"]
                    and len(graph_list)-len(witnesses.links) == delta["distinct_fallback_graphs"], "graph census")
            require(len({g["id"] for g in graph_list}) == len(graph_list), "graph IDs unique")
            for g in graph_list:
                model = {k: g[k] for k in ("bulk_vertices", "edge_weight_denominator", "edges")}
                require(g["model_sha256"] == digest(model) and g["id"] == "G-" + digest(model)[:24], "graph content ID")
                require(g["edge_weight_denominator"] == g["vector_denominator"] == 1, "integer graph convention")
                require(len(g["vector_numerators"]) == 51 and all(type(v) is int and v >= 0 for v in g["vector_numerators"]), "graph vector shape")
        if through10 or args.stage == "graphs":
            checked, cross = 0, 0
            for g in graph_list:
                computed = [exact_cut(g, p) for p in PARTITIONS]
                require(computed == g["vector_numerators"], "graph cut mismatch: " + g["id"])
                if g["bulk_vertices"] <= 2 and cross < 10000:
                    require([brute_cut(g, p) for p in PARTITIONS] == computed, "independent brute-cut mismatch")
                    cross += 51
                checked += 1
                if checked % 500 == 0:
                    print(f"Exact graph vectors: {checked}/{len(graph_list)}", flush=True)
            report["graphs"] = {"passed": checked, "exact_coordinates": checked * 51,
                                "reference_brute_force_coordinates": cross,
                                "method": "integer min-sum variable elimination on the original edge list"}
        if through10 or args.stage in ("ranks", "rays"):
            compiler = shutil.which("clang++") or shutil.which("g++")
            require(compiler is not None, "a C++17 compiler is required for batch rank replay")
            executable = audit / "native_rank"
            subprocess.run([compiler, "-O3", "-std=c++17", str(ROOT / "scripts/rank_check.cpp"), "-o", str(executable)], check=True, capture_output=True, text=True)
        if through10 or args.stage == "rays":
            report["rays"] = verify_rays(facets, witnesses, catalogue, executable)
        if through10 or args.stage == "ranks":
            vectors = witnesses.vectors()
            offsets = {ref: i for i, ref in enumerate(vectors)}
            distribution, repaired = collections.Counter(), set()
            temp = audit / "rank_input.tmp"
            with temp.open("w") as output:
                output.write(f"{len(graph_list)} {len(portable)}\n")
                for vector in vectors.values():
                    output.write(" ".join(map(str, vector)) + "\n")
                count = 0
                for f, c in itertools.zip_longest(facets, iter_records(ROOT, "rank-certificates")):
                    require(f is not None and c is not None and f["id"] == c["id"], "rank binding/count")
                    ids, outside = c["saturated_refs"], c["outside_ref"]
                    require(all(type(i) is int and i in offsets for i in [*ids, outside]) and outside not in ids,
                            "invalid or nonpreferred reference")
                    if f["id"] in repairs:
                        i, size, _ = repairs[f["id"]]
                        require(history[i]["id"] == f["id"] and history[i]["certificate"]["h"] == f["normal"]
                                and 0 < size < 50, "historical repair binding")
                        repaired.add(f["id"])
                    require(outside >= 0 and ids == sorted(ids, key=lambda j:j < 0), "ray-first order")
                    distribution[str(sum(j >= 0 for j in ids))] += 1
                    require(f["number"] >= 73668 or min(ids) >= 0, "old facet needs a fallback")
                    require(len(ids) == len(set(ids)) == 50 and c["required_rank"] == 50 and c["rank_prime"] == 1000003, "rank witness count/prime")
                    output.write(f["id"] + " " + " ".join(map(str, f["normal"])) + " "
                                 + " ".join(str(offsets[g]) for g in ids) + " "
                                 + str(offsets[outside]) + "\n")
                    count += 1
            residues = audit / "rank_minors.csv"
            pending = residues.with_suffix(".tmp")
            header = "facet_id,deleted_column,det_mod_1000003\n"
            with temp.open() as incoming, pending.open("w") as outgoing:
                outgoing.write(header)
                outgoing.flush()  # C++ writes directly to the shared file descriptor.
                run = subprocess.run([str(executable)], stdin=incoming, stdout=outgoing)
            require(run.returncode == 0, "exact native rank replay failed")
            with pending.open() as stream:
                require(next(stream) == header, "minor header")
                for f, line in zip(facets, stream, strict=True):
                    key, col, residue = line.strip().split(",")
                    require(key == f["id"] and int(col) == next(j for j,x in enumerate(f["normal"]) if x)
                            and 0 < int(residue) < 1000003, "new basis minor")
            require(repaired == repairs.keys() and distribution == catalogue["saturated_ray_counts"],
                    "repair and ray coverage")
            pending.replace(residues)
            temp.unlink()
            report["ranks"] = {"passed": count, "rank": 50, "ambient_rank": 51, "prime": 1000003,
                               "historical_repairs_recertified": len(repaired), "saturated_ray_counts": dict(distribution),
                               "ray_slots": sum(int(k)*v for k,v in distribution.items()), "ray_outside": count,
                               "method": "exact integer saturation and nonzero 50x50 modular minors",
                               "minors_sha256": file_hash(residues), "compiler": compiler,
                               "source_sha256": file_hash(ROOT / "scripts/rank_check.cpp"), "exit_code": run.returncode}
        if through10:
            report["type1112_through10"] = verify_through10(facets, compiler, catalogue)
            report["facethood_scope"]["all_catalogued_facethood_replayed"] = True
        if through11:
            from verify_through11 import verify_through11
            report["type1112_through11"] = verify_through11(facets, compiler, catalogue, report["type1112_through10"])
            print("TYPE1112_RHS_LE_11_COMPLETE_1922", flush=True)
        report["status"] = "PASS"
    except Exception as error:
        report["status"], report["error"] = "FAIL", str(error)
        raise
    finally:
        report["seconds"] = time.monotonic() - start
        report["verifier_sha256"] = file_hash(Path(__file__))
        report["core_sha256"] = file_hash(ROOT / "src/hmec/core.py")
        write_json(audit / ("VERIFY_" + args.stage.upper() + ".json"), report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

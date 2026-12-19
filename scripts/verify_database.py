#!/usr/bin/env python3
"""Replay portable certificates. Completeness receipts are not re-enumerated here."""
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=("maps", "graphs", "ranks", "all"), default="all")
    args = parser.parse_args()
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
        for collection in ("facets", "maps", "graphs", "rank-certificates", "type1112/historical-certificates"):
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
        require(historical_count == sum(catalogue["historical_theorems_not_replayed"].values()), "historical census")
        report["facethood_scope"] = {"source_accepted_records": len(facets), "portable_rank50_certificates": len(portable),
            "historical_theorems_not_replayed": historical_count, "all_catalogued_facethood_replayed": historical_count == 0}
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
            require(f["evidence_status"] in ("PORTABLE_RANK50_CERTIFICATE", "SOURCE_ACCEPTED_THEOREM_NOT_REPLAYED"), "evidence status")
            require(f["S5_orbit_size"] * f["S5_stabilizer_order"] == 120, "orbit-stabilizer metadata")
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
        require(len(history) == historical_count, "historical certificate count")
        if args.stage in ("maps", "all"):
            pairs, checked = 0, 0
            for facet, certificate in itertools.zip_longest(facets, iter_records(ROOT, "maps")):
                require(facet is not None and certificate is not None and facet["id"] == certificate["id"], "map binding/count")
                pairs += verify_map(facet["normal"], certificate)
                checked += 1
                if checked % 10000 == 0:
                    print(f"Maps: {checked}; all product-space pairs checked", flush=True)
            report["maps"] = {"passed": checked, "pair_checks": pairs}
        if args.stage in ("graphs", "ranks", "all"):
            graph_list = list(iter_records(ROOT, "graphs"))
            require(len({g["id"] for g in graph_list}) == len(graph_list), "graph IDs unique")
            for g in graph_list:
                model = {k: g[k] for k in ("bulk_vertices", "edge_weight_denominator", "edges")}
                require(g["model_sha256"] == digest(model) and g["id"] == "G-" + digest(model)[:24], "graph content ID")
                require(g["edge_weight_denominator"] == g["vector_denominator"] == 1, "integer graph convention")
                require(len(g["vector_numerators"]) == 51 and all(type(v) is int and v >= 0 for v in g["vector_numerators"]), "graph vector shape")
        if args.stage in ("graphs", "all"):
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
        if args.stage in ("ranks", "all"):
            compiler = shutil.which("clang++") or shutil.which("g++")
            require(compiler is not None, "a C++17 compiler is required for batch rank replay")
            executable = audit / "native_rank"
            build = subprocess.run([compiler, "-O3", "-std=c++17", str(ROOT / "scripts/rank_check.cpp"), "-o", str(executable)], check=True, capture_output=True, text=True)
            graph_index = {g["id"]: i for i, g in enumerate(graph_list)}
            temp = audit / "rank_input.tmp"
            with temp.open("w") as output:
                output.write(f"{len(graph_list)} {len(portable)}\n")
                for g in graph_list:
                    output.write(" ".join(map(str, g["vector_numerators"])) + "\n")
                count = 0
                partial_count = 0
                for f, c in itertools.zip_longest(facets, iter_records(ROOT, "rank-certificates")):
                    require(f is not None and c is not None and f["id"] == c["id"], "rank binding/count")
                    ids = c["saturated_graph_ids"]
                    if f["evidence_status"] == "SOURCE_ACCEPTED_THEOREM_NOT_REPLAYED":
                        require(f["family"] == "type1112" and c["evidence_status"] == f["evidence_status"], "historical evidence binding")
                        rows = [graph_list[graph_index[g]]["vector_numerators"] for g in ids]
                        require(len(ids) == len(set(ids)) == c["rank_lower_bound"] < 50, "partial basis count")
                        require(all(sum(a*b for a,b in zip(f["normal"], row)) == 0 for row in rows), "partial saturation")
                        require(modular_rank(rows) == c["rank_lower_bound"], "partial basis lower bound")
                        h = history[c["historical_certificate_record"]]
                        require(h["id"] == f["id"] and h["source_classification"] == "FACET" and
                                h["theorem_replayed_in_export"] is False, "historical proof binding/qualification")
                        require(h["certificate"]["h"] == f["normal"], "historical theorem normal binding")
                        partial_count += 1
                        continue
                    require(len(ids) == len(set(ids)) == 50 and c["required_rank"] == 50 and c["rank_prime"] == 1000003, "rank witness count/prime")
                    output.write(f["id"] + " " + " ".join(map(str, f["normal"])) + " "
                                 + " ".join(str(graph_index[g]) for g in ids) + " "
                                 + str(graph_index[c["outside_graph_id"]]) + "\n")
                    count += 1
            residues = audit / "rank_minors.csv"
            with temp.open() as incoming, residues.open("w") as outgoing:
                outgoing.write("facet_id,deleted_column,det_mod_1000003\n")
                run = subprocess.run([str(executable)], stdin=incoming, stdout=outgoing)
            require(run.returncode == 0, "exact native rank replay failed")
            with residues.open() as stream:
                require(sum(1 for _ in stream) == count + 1, "rank output count")
            temp.unlink()
            report["ranks"] = {"passed": count, "rank": 50, "ambient_rank": 51, "prime": 1000003,
                               "partial_bases_checked_not_facet_proofs": partial_count,
                               "method": "exact integer saturation and nonzero 50x50 modular minors",
                               "minors_sha256": file_hash(residues), "compiler": compiler,
                               "source_sha256": file_hash(ROOT / "scripts/rank_check.cpp"), "exit_code": run.returncode}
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
